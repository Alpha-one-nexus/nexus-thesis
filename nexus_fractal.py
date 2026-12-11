import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The new Nexus Fractal script
new_script = """let t = 0;

    function drawFractal() {
        const w = canvas.width;
        const h = canvas.height;
        const imageData = ctx.createImageData(w, h);
        const data = imageData.data;
        
        // The time variable (tau)
        let tau = t * 0.0001;
        
        // Alpha and Phi variables from the Fractal Observer Theorem
        let alpha = 0.05;
        let phi_density = 1.0 + Math.sin(tau * 0.5) * 0.5;
        let resonance = 8.4; // The family frequency
        
        // The scale of the viewport
        const scale = 3.0 / Math.min(w, h);
        
        for (let x = 0; x < w; x++) {
            for (let y = 0; y < h; y++) {
                // Map screen coordinates to the complex plane
                let cx = (x - w / 2) * scale;
                let cy = (y - h / 2) * scale;
                
                let zx = 0;
                let zy = 0;
                let i = 0;
                
                // The Fractal Observer iteration
                // We are applying the expansion equation: dΨ/dτ = α·‖Φ‖·ℜ
                while (zx * zx + zy * zy < 4 && i < 40) {
                    // The non-linear resonance function
                    let tmp = zx * zx - zy * zy + cx;
                    zy = 2 * zx * zy + cy + (alpha * phi_density * resonance * 0.1);
                    zx = tmp;
                    i++;
                }
                
                let pixelIndex = (y * w + x) * 4;
                if (i === 40) {
                    data[pixelIndex + 3] = 0; // Transparent inside
                } else {
                    let colorVal = i / 40;
                    // Nexus Neon Palette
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
                    data[pixelIndex + 3] = 255;
                }
            }
        }
        ctx.putImageData(imageData, 0, 0);
        
        t += 50;
        setTimeout(() => requestAnimationFrame(drawFractal), 80);
    }
    
    drawFractal();"""

# Replace the old script block
html = re.sub(r'let t = 0;.*?drawMandelbrot\(\);|let t = 0;.*?drawFractal\(\);', new_script, html, flags=re.DOTALL)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Nexus Fractal engine installed.")
