import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Remove the canvas element and the script block entirely
html = re.sub(r'<!-- MANDELBROT BACKGROUND -->.*?<!-- END MANDELBROT BACKGROUND -->', '', html, flags=re.DOTALL)

# 2. Just in case the comments were stripped in a previous edit, remove any stray canvas or script blocks
html = re.sub(r'<canvas id="mandelbrot-canvas".*?</canvas>', '', html, flags=re.DOTALL)
html = re.sub(r'<script>\s*const canvas = document\.getElementById\(\'mandelbrot-canvas\'\);.*?</script>', '', html, flags=re.DOTALL)

# 3. Ensure the body background is the correct dark gray
if 'background-color: #0d1117;' not in html:
    html = html.replace('body {', 'body { background-color: #0d1117;', 1)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Fractal background successfully removed. Returning to the dark void.")
