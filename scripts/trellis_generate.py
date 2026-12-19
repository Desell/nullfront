#!/usr/bin/env python3
"""Generate GLB meshes from images with local TRELLIS.2 (see CLAUDE.md for how to run)."""

from __future__ import annotations

import argparse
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
    parser.add_argument("--overwrite", action="store_true", help="batch mode: redo existing outputs")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--decimation", type=int, default=15000, help="target face count")
    parser.add_argument("--texture-size", type=int, default=1024)
    return parser


def collect_jobs(args: argparse.Namespace, parser: argparse.ArgumentParser) -> list[tuple[Path, Path]]:
    if args.input:
        if not args.output:
            parser.error("--input requires --output")
        return [(args.input, args.output)]
    if args.output:
        parser.error("--output is only for --input; use --out-dir with --batch-dir")
    images = sorted(p for p in args.batch_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)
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
    from PIL import Image
    from trellis2.pipelines import Trellis2ImageTo3DPipeline
    import o_voxel

    pipeline = Trellis2ImageTo3DPipeline.from_pretrained("microsoft/TRELLIS.2-4B")
    pipeline.cuda()
    for src, dst in todo:
        mesh = pipeline.run(Image.open(src), seed=args.seed)[0]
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
