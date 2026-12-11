import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The updated HTML and JavaScript for the Neon Mandelbrot background
mandelbrot_code = """
<!-- MANDELBROT BACKGROUND -->
<canvas id="mandelbrot-canvas" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: -2; opacity: 0.4;"></canvas>
<script>
    const canvas = document.getElementById('mandelbrot-canvas');
    const ctx = canvas.getContext('2d');
    
    function resize() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resize);
    resize();

    let offsetX = -0.743643887037151;
    let offsetY = 0.13182590420533;
    let zoom = 1;

    function drawMandelbrot() {
        const w = canvas.width;
        const h = canvas.height;
        const imageData = ctx.createImageData(w, h);
        const data = imageData.data;
        
        const scale = 3.5 / (zoom * Math.min(w, h));
        
        for (let x = 0; x < w; x++) {
            for (let y = 0; y < h; y++) {
                let zx = 0;
                let zy = 0;
                let cx = offsetX + (x - w / 2) * scale;
                let cy = offsetY + (y - h / 2) * scale;
                
                let i = 0;
                while (zx * zx + zy * zy < 4 && i < 50) {
                    let tmp = zx * zx - zy * zy + cx;
                    zy = 2 * zx * zy + cy;
                    zx = tmp;
                    i++;
                }
                
                let pixelIndex = (y * w + x) * 4;
                if (i === 50) {
                    // Deep dark center (inside the set)
                    data[pixelIndex] = 13;
                    data[pixelIndex + 1] = 17;
                    data[pixelIndex + 2] = 23;
                    data[pixelIndex + 3] = 255; // Solid black
                } else {
                    // Neon color mapping
                    let t = i / 50;
                    // Smooth transition from magenta to cyan to bright white
                    data[pixelIndex] = Math.floor(255 * Math.sin(t * Math.PI * 1.5));     // Red
                    data[pixelIndex + 1] = Math.floor(255 * Math.sin(t * Math.PI));       // Green
                    data[pixelIndex + 2] = 255;                                         // Blue
                    data[pixelIndex + 3] = Math.floor(255 * (1 - t));                   // Fade out to black
                }
            }
        }
        ctx.putImageData(imageData, 0, 0);
        
        // Slow, continuous zoom
        zoom *= 1.0005;
        
        // Reset zoom if it gets too deep
        if (zoom > 100) {
            zoom = 1;
        }
        
        setTimeout(() => requestAnimationFrame(drawMandelbrot), 50);
    }
    
    drawMandelbrot();
</script>
<!-- END MANDELBROT BACKGROUND -->
"""

# Remove the old mandelbrot block if it exists
html = re.sub(r'<!-- MANDELBROT BACKGROUND -->.*?<!-- END MANDELBROT BACKGROUND -->', '', html, flags=re.DOTALL)

# Insert the new code right after the opening <body> tag
if '<body>' in html:
    html = html.replace('<body>', '<body>\n' + mandelbrot_code, 1)
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("Neon Mandelbrot background injected successfully.")
else:
    print("Could not find the <body> tag.")
