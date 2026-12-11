import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The new animated Mandelbrot code
mandelbrot_code = """
<!-- MANDELBROT BACKGROUND -->
<canvas id="mandelbrot-canvas" style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: -2; opacity: 0.6;"></canvas>
<script>
    const canvas = document.getElementById('mandelbrot-canvas');
    const ctx = canvas.getContext('2d');
    
    function resize() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resize);
    resize();

    let t = 0;

    function drawMandelbrot() {
        const w = canvas.width;
        const h = canvas.height;
        const imageData = ctx.createImageData(w, h);
        const data = imageData.data;
        
        // Continuous, slow orbital drift and zoom
        let zoom = 2.5 + Math.sin(t * 0.0002) * 2.0; 
        let offsetX = -0.743643887037151 + Math.cos(t * 0.0001) * 0.05;
        let offsetY = 0.13182590420533 + Math.sin(t * 0.0001) * 0.05;
        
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
                    data[pixelIndex] = 13;
                    data[pixelIndex + 1] = 17;
                    data[pixelIndex + 2] = 23;
                    data[pixelIndex + 3] = 255;
                } else {
                    let colorVal = i / 50;
                    // Neon cyan/magenta gradient
                    data[pixelIndex] = Math.floor(255 * Math.sin(colorVal * Math.PI));       // Red
                    data[pixelIndex + 1] = Math.floor(255 * Math.sin(colorVal * Math.PI / 2)); // Green
                    data[pixelIndex + 2] = 255;                                                // Blue
                    data[pixelIndex + 3] = Math.floor(255 * (1 - colorVal));                   // Alpha fade
                }
            }
        }
        ctx.putImageData(imageData, 0, 0);
        
        t += 50; // Advance time
        setTimeout(() => requestAnimationFrame(drawMandelbrot), 50);
    }
    
    drawMandelbrot();
</script>
<!-- END MANDELBROT BACKGROUND -->
"""

# Remove the old block
html = re.sub(r'<!-- MANDELBROT BACKGROUND -->.*?<!-- END MANDELBROT BACKGROUND -->', '', html, flags=re.DOTALL)

# Insert the new code
if '<body>' in html:
    html = html.replace('<body>', '<body>\n' + mandelbrot_code, 1)
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("Animated Mandelbrot background injected successfully.")
else:
    print("Could not find the <body> tag.")
