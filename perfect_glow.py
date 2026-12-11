import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Set the canvas opacity to 0.35
html = re.sub(r'<canvas id="mandelbrot-canvas" style="[^"]*">', 
              '<canvas id="mandelbrot-canvas" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: -2; opacity: 0.35;"></canvas>', 
              html)

# 2. Replace the color mapping to be bright neon, but keep the alpha channel high enough to be seen
# We will use a regex that finds the current color mapping block and replaces it.
new_colors = """let colorVal = i / 50;
                    
                    // High-contrast neon cyberpunk palette
                    if (colorVal < 0.5) {
                        // Electric Cyan to Deep Blue
                        data[pixelIndex] = Math.floor(77 + (0 - 77) * (colorVal * 2));     // Red
                        data[pixelIndex + 1] = Math.floor(217 + (0 - 217) * (colorVal * 2)); // Green
                        data[pixelIndex + 2] = Math.floor(255 + (150 - 255) * (colorVal * 2)); // Blue
                    } else {
                        // Deep Blue to Neon Magenta
                        let t2 = (colorVal - 0.5) * 2;
                        data[pixelIndex] = Math.floor(0 + (255 - 0) * t2);       // Red
                        data[pixelIndex + 1] = Math.floor(0 + (0 - 0) * t2);     // Green
                        data[pixelIndex + 2] = Math.floor(150 + (255 - 150) * t2); // Blue
                    }
                    data[pixelIndex + 3] = 255; // Solid colors, let the canvas opacity handle the fade"""

# Find the current color block and replace it
pattern = re.compile(r'let colorVal = i / 50;.*?data\[pixelIndex \+ 3\] = Math\.floor\(255 \* \(1 - colorVal\) \* 0\.5\);', re.DOTALL)
html = pattern.sub(new_colors, html)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Background adjusted to perfect neon glow.")
