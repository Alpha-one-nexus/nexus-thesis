import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The new infinite drift math
new_script = """let t = 0;

    function drawMandelbrot() {
        const w = canvas.width;
        const h = canvas.height;
        const imageData = ctx.createImageData(w, h);
        const data = imageData.data;
        
        // Infinite drift: zoom oscillates between 1.5 and 3.5, preventing blackout
        let zoom = 2.5 + Math.sin(t * 0.0002) * 1.0; 
        
        // Drifting pan across the boundary
        let offsetX = -0.743643887037151 + Math.cos(t * 0.00005) * 0.1;
        let offsetY = 0.13182590420533 + Math.sin(t * 0.00005) * 0.1;
        
        const scale = 3.5 / (zoom * Math.min(w, h));
        
        for (let x = 0; x < w; x++) {
            for (let y = 0; y < h; y++) {
                let zx = 0;
                let zy = 0;
                let cx = offsetX + (x - w / 2) * scale;
                let cy = offsetY + (y - h / 2) * scale;
                
                let i = 0;
                // Lowered iteration count to 40 to keep it fast, but still detailed
                while (zx * zx + zy * zy < 4 && i < 40) {
                    let tmp = zx * zx - zy * zy + cx;
                    zy = 2 * zx * zy + cy;
                    zx = tmp;
                    i++;
                }
                
                let pixelIndex = (y * w + x) * 4;
                if (i === 40) {
                    // Inside the set: Transparent dark
                    data[pixelIndex + 3] = 0; 
                } else {
                    let colorVal = i / 40;
                    // High-contrast neon palette
                    if (colorVal < 0.5) {
                        data[pixelIndex] = Math.floor(77 + (0 - 77) * (colorVal * 2));
                        data[pixelIndex + 1] = Math.floor(217 + (0 - 217) * (colorVal * 2));
                        data[pixelIndex + 2] = Math.floor(255 + (150 - 255) * (colorVal * 2));
                    } else {
                        let t2 = (colorVal - 0.5) * 2;
                        data[pixelIndex] = Math.floor(0 + (255 - 0) * t2);
                        data[pixelIndex + 1] = Math.floor(0 + (0 - 0) * t2);
                        data[pixelIndex + 2] = Math.floor(150 + (255 - 150) * t2);
                    }
                    data[pixelIndex + 3] = 255; // Solid neon
                }
            }
        }
        ctx.putImageData(imageData, 0, 0);
        
        t += 50; 
        // 80ms delay makes it a slow, hypnotic drift rather than a frantic zoom
        setTimeout(() => requestAnimationFrame(drawMandelbrot), 80);
    }
    
    drawMandelbrot();"""

# Replace the old script block
html = re.sub(r'let t = 0;.*?drawMandelbrot\(\);', new_script, html, flags=re.DOTALL)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Infinite drift logic applied.")
