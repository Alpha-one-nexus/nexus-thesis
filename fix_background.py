import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Find and replace the canvas style to drop opacity
html = re.sub(r'<canvas id="mandelbrot-canvas" style="[^"]*">', 
              '<canvas id="mandelbrot-canvas" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: -2; opacity: 0.15;"></canvas>', 
              html)

# Find the drawMandelbrot function and adjust the colors to be darker and less opaque
# We replace the neon color mapping block with a darker, more subtle palette
old_colors = """
                    let colorVal = i / 50;
                    // Neon cyan/magenta gradient
                    data[pixelIndex] = Math.floor(255 * Math.sin(colorVal * Math.PI));       // Red
                    data[pixelIndex + 1] = Math.floor(255 * Math.sin(colorVal * Math.PI / 2)); // Green
                    data[pixelIndex + 2] = 255;                                                // Blue
                    data[pixelIndex + 3] = Math.floor(255 * (1 - colorVal));                   // Alpha fade
"""

new_colors = """
                    let colorVal = i / 50;
                    // Darker, subtle cyan/blue glow
                    data[pixelIndex] = Math.floor(50 * Math.sin(colorVal * Math.PI));        // Low Red
                    data[pixelIndex + 1] = Math.floor(150 * Math.sin(colorVal * Math.PI / 2)); // Medium Green
                    data[pixelIndex + 2] = 200;                                                // Medium Blue
                    data[pixelIndex + 3] = Math.floor(255 * (1 - colorVal) * 0.5);             // Fade out, max 50% alpha
"""

if old_colors in html:
    html = html.replace(old_colors, new_colors)
    print("Adjusted Mandelbrot colors to dark theme.")
else:
    # If the exact string doesn't match (due to formatting), we'll use a regex to find the block
    html = re.sub(r'let colorVal = i / 50;.*?data\[pixelIndex \+ 3\] = Math\.floor\(255 \* \(1 - colorVal\)\);', 
                  new_colors.strip(), 
                  html, flags=re.DOTALL)
    print("Adjusted Mandelbrot colors via regex.")

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)
