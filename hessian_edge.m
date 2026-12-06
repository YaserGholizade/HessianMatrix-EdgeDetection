function [edges, response] = hessian_edge(input, threshold)
%HESSIAN_EDGE Detect edges with B-spline filters and a Hessian eigenvector.
%   [EDGES, RESPONSE] = HESSIAN_EDGE(INPUT, THRESHOLD) accepts an image
%   filename or an H-by-W, H-by-W-by-3, or H-by-W-by-4 image array.
%   THRESHOLD is a fraction of the peak response, between 0 and 1
%   (default 0.15). EDGES is logical and RESPONSE contains the raw scores.

    if nargin < 2
        threshold = 0.15;
    end
    validateattributes(threshold, {'numeric'}, ...
        {'real', 'finite', 'scalar', '>=', 0, '<=', 1}, mfilename, 'threshold');

    if ischar(input) || (isstring(input) && isscalar(input))
        [input, map] = imread(char(input));
        if ~isempty(map)
            % Indexed integer files use zero-based palette indices.
            indices = double(input) + (isinteger(input) || islogical(input));
            input = reshape(map(indices(:), :), [size(input), 3]);
        end
    end
    validateattributes(input, {'numeric', 'logical'}, ...
        {'real', 'finite', 'nonempty', 'nonsparse'}, mfilename, 'input');
    channels = size(input, 3);
    if ndims(input) > 3 || ~ismember(channels, [1, 3, 4])
        error('hessian_edge:ImageShape', 'Expected a grayscale, RGB, or RGBA image.');
    end

    gray = double(input(:, :, 1:min(channels, 3)));
    peak = max(abs(gray(:)));
    if peak > 0
        gray = gray / peak;
    end
    if channels >= 3
        gray = 0.299 * gray(:, :, 1) + 0.587 * gray(:, :, 2) + 0.114 * gray(:, :, 3);
    end
    gray = gray - min(gray(:));
    span = max(gray(:));
    if span > 0
        gray = gray / span;
    end

    h = [1, 3, 3, 1] / 8;
    g = [-2, 2];
    smooth = filter_image(gray, h, h);
    wx = filter_image(smooth, g, h);
    wy = filter_image(smooth, h, g);
    hxx = filter_image(wx, g, h);
    hyy = filter_image(wy, h, g);
    hxy = filter_image(smooth, g, g);

    % The half-angle gives the direction for the algebraically larger
    % eigenvalue. A negative trace makes the other eigenvalue dominant.
    theta = 0.5 * atan2(2 * hxy, hxx - hyy);
    theta(hxx == hyy & hxy == 0) = 0;
    negative = hxx + hyy < 0;
    theta(negative) = theta(negative) + pi / 2;
    response = hypot(cos(theta) .* wx, sin(theta) .* wy);
    edges = response > double(threshold) * max(response(:));
end

function out = filter_image(image, horizontal, vertical)
    % Replicate each axis at the boundary, with the same even-kernel
    % alignment as the original MATLAB conv(..., 'same') scripts.
    [height, width] = size(image);
    left = floor((numel(horizontal) - 1) / 2);
    right = numel(horizontal) - 1 - left;
    top = floor((numel(vertical) - 1) / 2);
    bottom = numel(vertical) - 1 - top;
    columns = [ones(1, left), 1:width, width * ones(1, right)];
    rows = [ones(1, top), 1:height, height * ones(1, bottom)];
    out = conv2(vertical(:), horizontal, image(rows, columns), 'valid');
end
