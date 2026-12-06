# Hessian Matrix Edge Detection

Detect edges in grayscale and color images using B-spline wavelet filters and the dominant direction of the image Hessian. This repository provides MATLAB and Python implementations of the response in Eq. (25) of the [2015 paper](JSCIENCES546481438371000.pdf).

Both implementations return a binary edge mask and an unthresholded response at the original image size. The examples below use the included cameraman image. To process your own image, supply its path.

## MATLAB

Open MATLAB in the repository folder, or add that folder to your MATLAB path. The detector uses base MATLAB.

```matlab
[edges, response] = hessian_edge('MatlabCode/cameraman.tif');
imwrite(edges, 'cameraman-edges.png');

% Use a higher threshold to retain fewer edges.
[edges, response] = hessian_edge('my-photo.jpg', 0.25);

% Pass an image already in memory.
[edges, response] = hessian_edge(imread('my-photo.jpg'));
```

## Python

Use Python 3.10 or later. From the repository folder, install the dependencies and run the command-line tool:

```sh
python -m pip install -r requirements.txt
python hessian_edge.py MatlabCode/cameraman.tif cameraman-edges.png
python hessian_edge.py my-photo.jpg photo-edges.png --threshold 0.25
```

To call it from Python:

```python
from hessian_edge import hessian_edge

edges, response = hessian_edge("my-photo.jpg", threshold=0.25)
# NumPy grayscale, RGB, or RGBA arrays also work.
```

## Inputs and threshold

- File inputs use the formats supported by MATLAB's `imread` or Python's Pillow, including common JPEG, PNG, GIF, and TIFF images. For animated or multipage files, the detector reads the first frame or page. The Python loader applies EXIF orientation when present.
- The functions accept nonempty grayscale, RGB, or RGBA arrays of real, finite values. Color is converted to luminance and alpha is ignored. For transparency to affect the result, composite the image on your chosen background before calling the detector. Edges between colors of equal luminance may be missed.
- The detector rescales nonconstant grayscale intensities to `[0, 1]` and uses replicated image boundaries. Constant images yield an empty edge mask.
- The threshold must be between `0` and `1` and defaults to `0.15`. Pixels with a response strictly above the threshold times the image's peak are edges. Try a lower value for faint edges or a higher value to suppress weaker responses. Output PNGs show edges in white.
- Processing is full resolution and in memory. Available RAM and the image decoder determine the practical limits on file size and format.

## Method and citation

The detector uses the original cubic B-spline smoothing and detail filters to estimate the horizontal and vertical wavelet details and the Hessian. It weights the two detail components by the eigenvector associated with the Hessian eigenvalue of greatest magnitude, as described in Eq. (25). The relative threshold and boundary handling are convenience choices for new images. The historical MATLAB scripts and paper figures use their own settings.

N. Aghazadeh and Y. Gholizade Atani (2015). *Edge Detection with Hessian Matrix Property Based on Wavelet Transform*. Journal of Sciences, Islamic Republic of Iran, 26(2), 163–170. [Paper PDF](JSCIENCES546481438371000.pdf)
