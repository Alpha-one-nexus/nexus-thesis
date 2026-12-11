import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Drop the opacity to 0.12 to make it a subtle background texture
html = re.sub(r'<canvas id="mandelbrot-canvas" style="[^"]*">', 
              '<canvas id="mandelbrot-canvas" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: -2; opacity: 0.12;"></canvas>', 
              html)

# 2. Drop the iteration limit from 40 to 20 to prevent lag and smooth the animation
html = html.replace('i < 40', 'i < 20')
html = html.replace('if (i === 40)', 'if (i === 20)')
html = html.replace('colorVal = (density / 40 + (i / 40))', 'colorVal = (density / 20 + (i / 20))')

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Background darkened and iteration limit reduced.")
