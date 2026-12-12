#!/usr/bin/env python3
"""Generate pottery-clay stop-motion character turnaround sheets and material style board.

Reads reusable JSON specs from `design/specs/` (`style_bible.json`, `santa_clay.json`,
`elf_clay.json`, `reindeer_clay.json`) and invokes the Gemini v1beta `generateContent`
image generation endpoint (`gemini-3.1-flash-image` with fallback to
`gemini-2.5-flash-image`) using `responseModalities: ['IMAGE']`.
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time
from typing import Any
import urllib.error
import urllib.request

try:
    from PIL import Image
except ImportError:
    Image = None  # type: ignore[assignment]

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SPECS_DIR = ROOT_DIR / "design" / "specs"
DEFAULT_OUTPUT_DIR = ROOT_DIR / "design" / "character_sheets"
DEFAULT_API_KEY = "AIzaSyCa7SSlZFLEOJtBRMvVRtztdKOxZgN-6jU"
DEFAULT_PRIMARY_MODEL = "gemini-3.1-flash-image"
DEFAULT_FALLBACK_MODELS = ["gemini-2.5-flash-image"]
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

CHARACTER_SPEC_FILES = [
    "santa_clay.json",
    "elf_clay.json",
    "reindeer_clay.json",
]


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def build_character_prompt(char_spec: dict[str, Any], style_bible: dict[str, Any]) -> str:
    rules = style_bible["core_material_rules"]
    sheet_std = style_bible["turnaround_sheet_standard"]

    dims_parts = [f"{k.replace('_', ' ')}: {v}m" for k, v in char_spec.get("dimensions_m", {}).items()]
    dims_text = ", ".join(dims_parts)

    palette_lines = []
    for part_name, info in char_spec.get("palette", {}).items():
        label = part_name.replace("_", " ")
        palette_lines.append(f"- {label}: {info['material']} ({info['hex']})")
    palette_block = "\n".join(palette_lines)

    details_block = "\n".join(f"- {item}" for item in char_spec.get("sculptural_details", []))
    tactility_block = ", ".join(rules.get("sculptural_tactility", []))
    views_text = " | ".join(char_spec.get("turnaround_views", []))
    negatives = ", ".join(sheet_std.get("negative_prompts", []))

    prompt = f"""Character Model Turnaround Reference Sheet for Stop-Motion Production.

SUBJECT: {char_spec['name']} ({char_spec['archetype']}, ID: {char_spec['character_id']}).
PROPORTIONS & DIMENSIONS: {dims_text}. {char_spec['silhouette_and_proportions']}

LAYOUT & VIEWS (LEFT TO RIGHT IN ONE WIDE 16:9 SHEET):
{sheet_std['layout']}
Views required left-to-right: {views_text}.
POSE: {char_spec['turnaround_pose']}
All three views must depict the exact same physical clay puppet at identical vertical scale, fully visible from top silhouette to grounded feet/hooves with clean margin.

SCULPTURAL & ANATOMICAL DETAILS:
{details_block}

CERAMIC & POTTERY CLAY MATERIAL PALETTE:
{palette_block}

MANDATORY MEDIUM & SURFACE FINISH:
- Medium: {rules['primary_medium']}.
- Finish: {rules['surface_finish']}
- Tactile craftsmanship: {tactility_block}.
- Inspiration: {', '.join(style_bible.get('aesthetic_references', []))}.

STUDIO BACKGROUND & LIGHTING:
- Background: {sheet_std['background']}
- Camera & Lighting: {sheet_std['lighting_and_camera']}
- Clean subtle typographic production header at very top edge only or completely text-free clean model sheet; NO messy callout lines obscuring the sculpt.

STRICTLY AVOID: {negatives}."""
    return prompt.strip()


def build_material_board_prompt(style_bible: dict[str, Any]) -> str:
    rules = style_bible["core_material_rules"]
    board = style_bible["material_board"]
    sheet_std = style_bible["turnaround_sheet_standard"]

    swatches_block = "\n".join(f"- {s}" for s in board.get("swatches", []))
    marks_block = "\n".join(f"- {m}" for m in board.get("sculpting_mark_studies", []))
    vignettes_block = "\n".join(f"- {v}" for v in board.get("environment_lighting_vignettes", []))
    negatives = ", ".join(sheet_std.get("negative_prompts", []))

    prompt = f"""Stop-Motion Production Visual Material, Clay Texture & Environment Lighting Style Board (16:9 presentation layout).

OVERALL AESTHETIC:
{style_bible['title']} — {', '.join(style_bible.get('aesthetic_references', []))}.
{rules['primary_medium']}. {rules['surface_finish']}

BOARD COMPOSITION (CLEAN ART-DIRECTION GRID ON NEUTRAL WARM STONE TABLETOP #E5DFD5):

1. TOP ROW — HANDMADE POTTERY CLAY MATERIAL SWATCH TILES (hand-pressed ceramic test discs/slabs photographed under macro studio raking light):
{swatches_block}

2. MIDDLE BAND — MACRO SCULPTING TOOL & SURFACE TEXTURE STUDIES (extreme macro close-up clay tiles):
{marks_block}

3. BOTTOM HALF — TWO MINIATURE STOP-MOTION SET & LIGHTING REFERENCE VIGNETTES:
{vignettes_block}

PHOTOGRAPHY & PRESENTATION:
Real physical tabletop stop-motion art-department reference board photographed with a sharp macro studio lens, crisp raking light revealing porous chalky earthenware grain, dry mineral slip, thumbprint whorls, wire-cut ridges, and wooden sculpting gouges.

STRICTLY AVOID: {negatives}."""
    return prompt.strip()


def _extract_inline_image(resp_json: dict[str, Any]) -> tuple[bytes, str]:
    for candidate in resp_json.get("candidates", []):
        content = candidate.get("content", {})
        for part in content.get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                return base64.b64decode(inline["data"]), mime
    raise RuntimeError(f"No inlineData image returned in response: {json.dumps(resp_json)[:600]}")


def _call_gemini_single_model(
    model: str,
    prompt: str,
    api_key: str,
    aspect_ratio: str | None,
    timeout_s: int = 180,
    max_retries: int = 2,
) -> tuple[bytes, str]:
    model_id = model.removeprefix("models/")
    url = f"{GEMINI_API_BASE}/{model_id}:generateContent"

    gen_configs: list[dict[str, Any]] = []
    if aspect_ratio:
        gen_configs.append({
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect_ratio},
        })
    gen_configs.append({"responseModalities": ["IMAGE"]})

    last_err: Exception | None = None
    for gen_cfg in gen_configs:
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        }).encode("utf-8")

        for attempt in range(1, max_retries + 1):
            req = urllib.request.Request(
                url,
                data=payload,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api_key,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                return _extract_inline_image(body)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                last_err = RuntimeError(f"HTTP {exc.code} from {model_id}: {err_body[:500]}")
                # If imageConfig is unsupported (HTTP 400), break inner loop to try bare responseModalities
                if exc.code == 400 and "imageConfig" in gen_cfg:
                    break
                # Do not waste retries if free-tier quota limit is literally 0
                if exc.code == 429 and "limit: 0" in err_body:
                    raise last_err from exc
                if exc.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                    time.sleep(2.5 * attempt)
                    continue
                raise last_err from exc
            except Exception as exc:
                last_err = exc
                if attempt < max_retries:
                    time.sleep(2.0 * attempt)
                    continue
                raise

    assert last_err is not None
    raise last_err


def _call_agy_image_generator(
    prompt: str,
    output_path: Path,
    aspect_ratio: str | None = "16:9",
    agy_model: str = "gemini-4-carbon-low",
    timeout_s: int = 300,
) -> tuple[bytes, str, str]:
    """Fallback via local Antigravity CLI (`agy`) `image-generator` Gemini image subagent."""
    agy_bin = shutil.which("agy") or shutil.which("agy.exe")
    if not agy_bin:
        candidate = Path.home() / "AppData" / "Local" / "agy" / "bin" / "agy.exe"
        if candidate.is_file():
            agy_bin = str(candidate)
    if not agy_bin:
        raise RuntimeError("Antigravity CLI (`agy`) not found on PATH for OAuth image-generator fallback.")

    out_resolved = output_path.resolve()
    out_resolved.parent.mkdir(parents=True, exist_ok=True)
    prompts_dir = out_resolved.parent / ".prompts"
    prompts_dir.mkdir(parents=True, exist_ok=True)
    prompt_file = prompts_dir / f"{out_resolved.stem}_prompt.txt"
    prompt_file.write_text(prompt, encoding="utf-8")

    before_mtime = out_resolved.stat().st_mtime_ns if out_resolved.exists() else -1
    prompt_posix = str(prompt_file).replace("\\", "/")
    out_posix = str(out_resolved).replace("\\", "/")
    ar = aspect_ratio or "16:9"

    instruction = (
        f"Read the full image generation brief from {prompt_posix}. "
        f"Invoke `invoke_subagent` with TypeName='image-generator' and Role='Clay Sheet Artist', "
        f"passing the ENTIRE contents of {prompt_posix} verbatim as Prompt "
        f"(explicitly requesting a {ar} widescreen aspect ratio). "
        f"When `image-generator` finishes and returns its saved PNG path, copy that exact PNG file "
        f"to {out_posix} (overwriting if it exists), verify {out_posix} exists and is non-empty, "
        f"and reply with the saved path."
    )

    cmd = [
        agy_bin,
        "--dangerously-skip-permissions",
        "--disable-slash-commands",
        "--model",
        agy_model,
        "--add-dir",
        str(out_resolved.parent),
        "-p",
        instruction,
    ]

    last_exc: Exception | None = None
    for attempt in range(1, 3):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=max(timeout_s, 240),
                check=False,
            )
            if out_resolved.exists() and out_resolved.stat().st_size > 0:
                if before_mtime < 0 or out_resolved.stat().st_mtime_ns != before_mtime:
                    prompt_file.unlink(missing_ok=True)
                    try:
                        prompts_dir.rmdir()
                    except OSError:
                        pass
                    return out_resolved.read_bytes(), "image/png", "agy/image-generator (gemini-image-oauth)"

            # Fallback: scan stdout for any generated .png path if copy step missed
            combined = f"{proc.stdout}\n{proc.stderr}"
            for match in re.findall(r"([A-Za-z]:[\\/][^\s`')\]\"]+\.png)", combined):
                cand = Path(match)
                if cand.is_file() and cand.stat().st_size > 0:
                    return cand.read_bytes(), "image/png", "agy/image-generator (gemini-image-oauth)"

            raise RuntimeError(
                f"agy exited {proc.returncode} without writing {out_posix}: {combined[-500:]}"
            )
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(3.0)
                continue
            raise

    assert last_exc is not None
    raise last_exc


def generate_image_with_fallback(
    prompt: str,
    api_key: str,
    models: list[str],
    output_path: Path | None = None,
    aspect_ratio: str | None = "16:9",
    timeout_s: int = 180,
    enable_agy_fallback: bool = True,
) -> tuple[bytes, str, str]:
    errors: list[str] = []
    for model in models:
        try:
            img_bytes, mime = _call_gemini_single_model(
                model=model,
                prompt=prompt,
                api_key=api_key,
                aspect_ratio=aspect_ratio,
                timeout_s=timeout_s,
            )
            return img_bytes, mime, model
        except Exception as exc:
            errors.append(f"{model}: {exc}")
            print(f"[WARN] Model {model} failed, trying fallback if available: {exc}", file=sys.stderr, flush=True)

    if enable_agy_fallback and output_path is not None:
        try:
            print(
                "[INFO] AI Studio REST quota unavailable; falling back to `agy` OAuth `image-generator`...",
                file=sys.stderr,
                flush=True,
            )
            return _call_agy_image_generator(
                prompt=prompt,
                output_path=output_path,
                aspect_ratio=aspect_ratio,
                timeout_s=max(timeout_s, 300),
            )
        except Exception as exc:
            errors.append(f"agy/image-generator: {exc}")
            print(f"[WARN] agy image-generator fallback failed: {exc}", file=sys.stderr, flush=True)

    raise RuntimeError("All configured Gemini image models failed:\n" + "\n".join(errors))


def save_and_verify_png(raw_bytes: bytes, output_path: Path) -> dict[str, Any]:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if Image is not None:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.load()
            # Convert to RGB/RGBA cleanly and always write canonical PNG
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.mode else "RGB")
            img.save(output_path, format="PNG", optimize=False)
        with Image.open(output_path) as verified:
            verified.verify()
        with Image.open(output_path) as reopened:
            width, height = reopened.size
            mode = reopened.mode
    else:
        # Stdlib PNG header verification fallback
        if not raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError("Pillow not installed and returned image bytes are not raw PNG.")
        output_path.write_bytes(raw_bytes)
        width, height = struct.unpack(">II", raw_bytes[16:24])
        mode = "PNG"

    disk_bytes = output_path.read_bytes()
    if not disk_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError(f"Written file lacks valid PNG signature: {output_path}")

    return {
        "path": str(output_path.resolve()).replace("\\", "/"),
        "size_bytes": len(disk_bytes),
        "width": width,
        "height": height,
        "mode": mode,
    }


def collect_jobs(specs_dir: Path, output_dir: Path, targets: set[str] | None) -> list[dict[str, Any]]:
    style_bible_path = specs_dir / "style_bible.json"
    if not style_bible_path.exists():
        raise FileNotFoundError(f"Missing style bible spec: {style_bible_path}")
    style_bible = load_json(style_bible_path)

    default_aspect = style_bible.get("turnaround_sheet_standard", {}).get("aspect_ratio", "16:9")
    jobs: list[dict[str, Any]] = []

    for spec_filename in CHARACTER_SPEC_FILES:
        spec_path = specs_dir / spec_filename
        if not spec_path.exists():
            raise FileNotFoundError(f"Missing character spec: {spec_path}")
        char_spec = load_json(spec_path)
        char_id = char_spec["character_id"]
        out_name = char_spec["output_filename"]
        if targets and char_id not in targets and out_name not in targets and Path(out_name).stem not in targets:
            continue
        jobs.append({
            "id": char_id,
            "output_path": output_dir / out_name,
            "aspect_ratio": char_spec.get("aspect_ratio", default_aspect),
            "prompt": build_character_prompt(char_spec, style_bible),
        })

    board = style_bible["material_board"]
    board_id = board["id"]
    board_out = board["output_filename"]
    if not targets or board_id in targets or board_out in targets or Path(board_out).stem in targets:
        jobs.append({
            "id": board_id,
            "output_path": output_dir / board_out,
            "aspect_ratio": board.get("aspect_ratio", "16:9"),
            "prompt": build_material_board_prompt(style_bible),
        })

    return jobs


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate pottery-clay stop-motion character turnaround sheets and material board via Gemini."
    )
    parser.add_argument(
        "--specs-dir",
        type=Path,
        default=DEFAULT_SPECS_DIR,
        help=f"Directory containing style_bible.json and character JSON specs (default: {DEFAULT_SPECS_DIR})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory for generated PNG sheets (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Optional subset of IDs or output names (e.g. santa_clay elf_clay style_material_board)",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_PRIMARY_MODEL,
        help=f"Primary Gemini image model (default: {DEFAULT_PRIMARY_MODEL})",
    )
    parser.add_argument(
        "--fallback-models",
        nargs="*",
        default=DEFAULT_FALLBACK_MODELS,
        help="Fallback Gemini image model(s) in priority order",
    )
    parser.add_argument(
        "--aspect-ratio",
        default=None,
        help="Override aspect ratio for all targets (e.g. 16:9, 4:3, 1:1)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        help="Concurrent generation workers (default: 2)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="Per-request HTTP timeout in seconds (default: 180)",
    )
    parser.add_argument(
        "--no-agy-fallback",
        action="store_true",
        help="Disable Antigravity CLI (`agy`) OAuth image-generator fallback when AI Studio REST returns 429",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print assembled prompts without calling the Gemini API",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    api_key = os.environ.get("GEMINI_API_KEY", DEFAULT_API_KEY).strip() or DEFAULT_API_KEY

    models = [args.model] + [m for m in (args.fallback_models or []) if m != args.model]
    targets = set(args.only) if args.only else None
    jobs = collect_jobs(args.specs_dir, args.output_dir, targets)

    if not jobs:
        print("No matching generation targets found.", file=sys.stderr)
        return 1

    if args.dry_run:
        for job in jobs:
            print(f"=== {job['id']} -> {job['output_path']} ({args.aspect_ratio or job['aspect_ratio']}) ===")
            print(job["prompt"])
            print()
        return 0

    def _run_job(job: dict[str, Any]) -> dict[str, Any]:
        t0 = time.monotonic()
        aspect = args.aspect_ratio or job["aspect_ratio"]
        print(f"[START] Generating {job['id']} -> {job['output_path'].name} (models={models}, aspect={aspect})...", flush=True)
        raw_bytes, source_mime, used_model = generate_image_with_fallback(
            prompt=job["prompt"],
            api_key=api_key,
            models=models,
            output_path=job["output_path"],
            aspect_ratio=aspect,
            timeout_s=args.timeout,
            enable_agy_fallback=not args.no_agy_fallback,
        )
        meta = save_and_verify_png(raw_bytes, job["output_path"])
        meta["id"] = job["id"]
        meta["model_used"] = used_model
        meta["source_mime_type"] = source_mime
        meta["elapsed_s"] = round(time.monotonic() - t0, 2)
        print(
            f"[DONE]  {job['id']}: {meta['path']} ({meta['width']}x{meta['height']}, "
            f"{meta['size_bytes']:,} bytes, model={used_model}, {meta['elapsed_s']}s)",
            flush=True,
        )
        return meta

    results: list[dict[str, Any]] = []
    failures: list[str] = []
    max_workers = max(1, min(args.workers, len(jobs)))

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {pool.submit(_run_job, job): job for job in jobs}
        for fut in as_completed(future_map):
            job = future_map[fut]
            try:
                results.append(fut.result())
            except Exception as exc:
                failures.append(f"{job['id']}: {exc}")
                print(f"[ERROR] {job['id']} failed: {exc}", file=sys.stderr, flush=True)

    # Sort results in canonical job order
    order = {job["id"]: idx for idx, job in enumerate(jobs)}
    results.sort(key=lambda r: order.get(r["id"], 999))

    print("\n=== GENERATION SUMMARY ===")
    print(json.dumps({"generated": results, "failures": failures}, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
