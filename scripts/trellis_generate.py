#!/usr/bin/env python3
"""Generate GLB meshes from images with local TRELLIS.2 (see CLAUDE.md for how to run)."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg"}
AABB = [[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Image -> GLB with TRELLIS.2")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="single mode: input image")
    mode.add_argument("--batch-dir", type=Path, help="batch mode: folder of images")
    parser.add_argument("--output", type=Path, help="single mode: output .glb path")
    parser.add_argument(
        "--out-dir", type=Path, default=Path("assets/models/raw"), help="batch mode output folder"
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="batch mode: redo existing outputs"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--decimation", type=int, default=15000, help="target face count")
    parser.add_argument("--texture-size", type=int, default=1024)
    parser.add_argument(
        "--pipeline-type",
        choices=["512", "1024", "1024_cascade", "1536_cascade"],
        default=None,
        help="TRELLIS.2 resolution pipeline (default: the model's own, 1024_cascade)",
    )
    parser.add_argument(
        "--ss-guidance",
        type=float,
        default=None,
        help="sparse-structure guidance (model default 7.5)",
    )
    parser.add_argument(
        "--ss-steps", type=int, default=None, help="sparse-structure steps (model default 12)"
    )
    parser.add_argument(
        "--slat-guidance",
        type=float,
        default=None,
        help="shape/texture latent guidance (model default 7.5)",
    )
    parser.add_argument(
        "--slat-steps", type=int, default=None, help="shape/texture latent steps (model default 12)"
    )
    return parser


def sampler_params(guidance: float | None, steps: int | None) -> dict:
    """Only the overrides the user gave; everything else keeps the model's own defaults."""
    params: dict = {}
    if guidance is not None:
        params["guidance_strength"] = guidance
    if steps is not None:
        params["steps"] = steps
    return params


def collect_jobs(
    args: argparse.Namespace, parser: argparse.ArgumentParser
) -> list[tuple[Path, Path]]:
    if args.input:
        if not args.input.is_file():
            parser.error(f"input image not found: {args.input}")
        if args.input.suffix.lower() not in IMAGE_EXTS:
            parser.error(f"unsupported input type (use png/jpg/jpeg): {args.input}")
        if not args.output:
            parser.error("--input requires --output")
        if args.output.suffix.lower() != ".glb":
            parser.error(f"--output must end in .glb: {args.output}")
        return [(args.input, args.output)]
    if args.output:
        parser.error("--output is only for --input; use --out-dir with --batch-dir")
    if not args.batch_dir.is_dir():
        parser.error(f"batch folder not found: {args.batch_dir}")
    images = sorted(p for p in args.batch_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)
    if not images:
        parser.error(f"no .png/.jpg/.jpeg images in {args.batch_dir}")
    return [(p, args.out_dir / f"{p.stem}.glb") for p in images]


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    jobs = collect_jobs(args, parser)
    single = args.input is not None
    todo = [(i, o) for i, o in jobs if single or args.overwrite or not o.exists()]
    for i, o in jobs:
        if (i, o) not in todo:
            print(f"[SKIP] {o}")
    if not todo:
        return 0

    # Heavy imports are deferred so --help and skip-only runs stay fast.
    # trellis2 is not pip-installed: it lives in the TRELLIS.2 checkout.
    home = Path(os.environ.get("TRELLIS2_HOME", Path.home() / "ai-3d" / "TRELLIS.2"))
    sys.path.insert(0, str(home))
    import o_voxel
    from PIL import Image
    from trellis2.pipelines import Trellis2ImageTo3DPipeline

    pipeline = Trellis2ImageTo3DPipeline.from_pretrained("microsoft/TRELLIS.2-4B")
    pipeline.cuda()
    failed = 0
    for src, dst in todo:
        try:
            image = Image.open(src)
            image.load()
        except Exception as err:  # noqa: BLE001 - report and keep the batch going
            print(f"[ERROR] cannot read {src}: {err}", file=sys.stderr)
            failed += 1
            continue
        mesh = pipeline.run(
            image,
            seed=args.seed,
            pipeline_type=args.pipeline_type,
            sparse_structure_sampler_params=sampler_params(args.ss_guidance, args.ss_steps),
            shape_slat_sampler_params=sampler_params(args.slat_guidance, args.slat_steps),
            tex_slat_sampler_params=sampler_params(args.slat_guidance, args.slat_steps),
        )[0]
        glb = o_voxel.postprocess.to_glb(
            vertices=mesh.vertices,
            faces=mesh.faces,
            attr_volume=mesh.attrs,
            coords=mesh.coords,
            attr_layout=mesh.layout,
            voxel_size=mesh.voxel_size,
            aabb=AABB,
            decimation_target=args.decimation,
            texture_size=args.texture_size,
            remesh=True,
            remesh_band=1,
            remesh_project=0,
            verbose=True,
        )
        dst.parent.mkdir(parents=True, exist_ok=True)
        glb.export(str(dst), extension_webp=True)
        print(f"[TRELLIS.2] {src} -> {dst}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
