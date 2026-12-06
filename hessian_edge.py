"""B-spline wavelet and Hessian edge detection for grayscale and color images."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

_SMOOTH = (0.125, 0.375, 0.375, 0.125)
_DETAIL = (-2.0, 2.0)


def _read_image(path):
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        if image.mode not in {"1", "L", "I", "F", "RGB", "RGBA"} and not image.mode.startswith("I;16"):
            image = image.convert("RGB")
        return np.asarray(image)


def _filter_axis(image, kernel, axis):
    # Match the crop for MATLAB's conv(..., 'same') with replicated borders.
    before = (len(kernel) - 1) // 2
    after = len(kernel) - 1 - before
    pad = [(0, 0), (0, 0)]
    pad[axis] = (before, after)
    padded = np.moveaxis(np.pad(image, pad, mode="edge"), axis, -1)
    result = np.zeros_like(np.moveaxis(image, axis, -1))
    length = result.shape[-1]
    for offset, weight in enumerate(reversed(kernel)):
        result += weight * padded[..., offset:offset + length]
    return np.moveaxis(result, -1, axis)


def _filter_image(image, horizontal, vertical):
    return _filter_axis(_filter_axis(image, horizontal, axis=1), vertical, axis=0)


def hessian_edge(image, threshold=0.15):
    """Return a boolean edge mask and the unthresholded response.

    Accepts an image path or a real H×W, H×W×1, H×W×3, or H×W×4 array.
    The threshold is a fraction of the peak response in [0, 1].
    """
    if np.ndim(threshold) != 0 or not 0 <= float(threshold) <= 1:
        raise ValueError("threshold must be a scalar between 0 and 1")
    if isinstance(image, (str, Path)):
        image = _read_image(image)
    pixels = np.asarray(image)
    if pixels.size == 0 or not (
        pixels.ndim == 2 or (pixels.ndim == 3 and pixels.shape[2] in (1, 3, 4))
    ):
        raise ValueError("expected a nonempty grayscale, RGB, or RGBA image")
    if pixels.dtype.kind not in "buif":
        raise ValueError("image values must be real numbers or booleans")
    pixels = pixels[..., :3] if pixels.ndim == 3 else pixels
    gray = pixels.astype(np.float64)
    if not np.all(np.isfinite(gray)):
        raise ValueError("image values must be finite")
    peak = np.max(np.abs(gray))
    if peak > 0:
        gray /= peak
    if gray.ndim == 3:
        if gray.shape[2] == 1:
            gray = gray[..., 0]
        else:
            gray = 0.299 * gray[..., 0] + 0.587 * gray[..., 1] + 0.114 * gray[..., 2]
    gray -= gray.min()
    span = gray.max()
    if span > 0:
        gray /= span

    smooth = _filter_image(gray, _SMOOTH, _SMOOTH)
    wx = _filter_image(smooth, _DETAIL, _SMOOTH)
    wy = _filter_image(smooth, _SMOOTH, _DETAIL)
    hxx = _filter_image(wx, _DETAIL, _SMOOTH)
    hyy = _filter_image(wy, _SMOOTH, _DETAIL)
    hxy = _filter_image(smooth, _DETAIL, _DETAIL)

    theta = 0.5 * np.arctan2(2 * hxy, hxx - hyy)
    theta[(hxx == hyy) & (hxy == 0)] = 0
    theta[hxx + hyy < 0] += np.pi / 2
    response = np.hypot(np.cos(theta) * wx, np.sin(theta) * wy)
    return response > float(threshold) * response.max(), response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="input image")
    parser.add_argument("output", type=Path, help="output PNG edge mask")
    parser.add_argument("--threshold", type=float, default=0.15,
                        help="fraction of peak response, from 0 to 1 (default: 0.15)")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("output must use a .png extension")
    if args.output.exists() and args.input.exists() and args.output.samefile(args.input):
        parser.error("input and output must be different files")
    try:
        edges, _ = hessian_edge(args.input, args.threshold)
        Image.fromarray(edges.astype(np.uint8) * 255).save(args.output, format="PNG")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
