function saturatedPixelMaskScore(r, g, b, alpha) {
  if (alpha < 24) {
    return 0;
  }
  const max = r >= g ? (r >= b ? r : b) : (g >= b ? g : b);
  const min = r <= g ? (r <= b ? r : b) : (g <= b ? g : b);
  const saturation = max === 0 ? 0 : (max - min) / max;
  const brightness = max / 255;
  if (saturation >= 0.22 && brightness >= 0.16 && brightness <= 0.92) {
    return saturation * (1 - Math.abs(brightness - 0.48));
  }
  return 0;
}

function neutralPixelMaskScore(r, g, b, alpha) {
  if (alpha < 24) {
    return 0;
  }
  const max = r >= g ? (r >= b ? r : b) : (g >= b ? g : b);
  const min = r <= g ? (r <= b ? r : b) : (g <= b ? g : b);
  const saturation = max === 0 ? 0 : (max - min) / max;
  const brightness = max / 255;
  if (saturation <= 0.16 && brightness >= 0.22 && brightness <= 0.62) {
    return 0.35 * (1 - Math.abs(brightness - 0.42));
  }
  return 0;
}

function findMaskedComponents(image, maskScore) {
  const { width, height, pixels } = image;
  const total = width * height;
  const visited = new Uint8Array(total);
  const queueIndex = new Int32Array(total);
  const queueScore = new Float64Array(total);
  const components = [];
  const lastCol = width - 1;
  const lastRow = height - 1;

  for (let y = 0; y < height; y += 1) {
    const rowStart = y * width;
    for (let x = 0; x < width; x += 1) {
      const startIndex = rowStart + x;
      if (visited[startIndex]) {
        continue;
      }
      visited[startIndex] = 1;
      const startOffset = startIndex * 4;
      const startScore = maskScore(
        pixels[startOffset],
        pixels[startOffset + 1],
        pixels[startOffset + 2],
        pixels[startOffset + 3],
      );
      if (startScore <= 0) {
        continue;
      }
      let head = 0;
      let tail = 1;
      let count = 0;
      let scoreSum = 0;
      let minX = x;
      let maxX = x;
      let minY = y;
      let maxY = y;
      queueIndex[0] = startIndex;
      queueScore[0] = startScore;

      while (head < tail) {
        const current = queueIndex[head];
        scoreSum += queueScore[head];
        head += 1;
        count += 1;
        const cy = (current / width) | 0;
        const cx = current - cy * width;
        if (cx < minX) minX = cx;
        if (cx > maxX) maxX = cx;
        if (cy < minY) minY = cy;
        if (cy > maxY) maxY = cy;

        if (cx > 0) {
          const left = current - 1;
          if (!visited[left]) {
            visited[left] = 1;
            const o = left * 4;
            const s = maskScore(pixels[o], pixels[o + 1], pixels[o + 2], pixels[o + 3]);
            if (s > 0) {
              queueIndex[tail] = left;
              queueScore[tail] = s;
              tail += 1;
            }
          }
        }
        if (cx < lastCol) {
          const right = current + 1;
          if (!visited[right]) {
            visited[right] = 1;
            const o = right * 4;
            const s = maskScore(pixels[o], pixels[o + 1], pixels[o + 2], pixels[o + 3]);
            if (s > 0) {
              queueIndex[tail] = right;
              queueScore[tail] = s;
              tail += 1;
            }
          }
        }
        if (cy > 0) {
          const up = current - width;
          if (!visited[up]) {
            visited[up] = 1;
            const o = up * 4;
            const s = maskScore(pixels[o], pixels[o + 1], pixels[o + 2], pixels[o + 3]);
            if (s > 0) {
              queueIndex[tail] = up;
              queueScore[tail] = s;
              tail += 1;
            }
          }
        }
        if (cy < lastRow) {
          const down = current + width;
          if (!visited[down]) {
            visited[down] = 1;
            const o = down * 4;
            const s = maskScore(pixels[o], pixels[o + 1], pixels[o + 2], pixels[o + 3]);
            if (s > 0) {
              queueIndex[tail] = down;
              queueScore[tail] = s;
              tail += 1;
            }
          }
        }
      }

      if (count >= 8) {
        components.push(buildComponent({ count, maxX, maxY, minX, minY, scoreSum }));
      }
    }
  }
  return components;
}

function buildComponent({ count, maxX, maxY, minX, minY, scoreSum }) {
  const boxWidth = maxX - minX + 1;
  const boxHeight = maxY - minY + 1;
  const boxArea = Math.max(1, boxWidth * boxHeight);
  return {
    area: count,
    x: minX,
    y: minY,
    width: boxWidth,
    height: boxHeight,
    center_x: minX + boxWidth / 2,
    center_y: minY + boxHeight / 2,
    density: count / boxArea,
    average_score: scoreSum / Math.max(1, count),
  };
}

export {
  findMaskedComponents,
  neutralPixelMaskScore,
  saturatedPixelMaskScore,
};
