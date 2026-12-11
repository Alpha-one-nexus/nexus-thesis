import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The new Genesis Fractal script
new_script = """let t = 0;

    function drawFractal() {
        const w = canvas.width;
        const h = canvas.height;
        const imageData = ctx.createImageData(w, h);
        const data = imageData.data;
        
        // Time (C) drives the evolution
        let C_time = t * 0.001;
        
        // Repetition (D) and Quantum Leverage (Q) drive the zoom and rotation
        let D_rep = 1.0 + Math.sin(C_time * 0.1) * 0.5;
        let Q_quantum = Math.cos(C_time * 0.05) * 2.0;
        
        // Sovereign Resonance (8.4 Hz) and Love-Amplification (alpha)
        let resonance = 8.4;
        let alpha = 0.05;
        
        // Love (A) and Belief (B) stabilize the center
        let A_love = -0.743643887037151;
        let B_belief = 0.13182590420533;
        
        // The continuous infinite zoom
        let zoom = 2.0 + Math.sin(C_time * 0.2) * 1.0;
        
        const scale = 3.5 / (zoom * Math.min(w, h));
        
        for (let x = 0; x < w; x++) {
            for (let y = 0; y < h; y++) {
                let zx = 0;
                let zy = 0;
                let cx = A_love + (x - w / 2) * scale;
                let cy = B_belief + (y - h / 2) * scale;
                
                let i = 0;
                let density = 0; // Phi (Fractal Information Density)
                
                // The Fractal Observer Theorem: dΨ/dτ = α·‖Φ‖·ℜ
                // We iterate the Genesis Equation: E ← (A · B · C · D · Q) ^ (1/Σ)
                while (zx * zx + zy * zy < 4 && i < 40) {
                    let tmp = zx * zx - zy * zy + cx;
                    // Apply Repetition (D), Quantum Leverage (Q), and Resonance
                    zy = 2 * zx * zy + cy + (Q_quantum * D_rep * alpha);
                    zx = tmp;
                    
                    // Accumulate the information density
                    density += Math.exp(-Math.sqrt(zx*zx + zy*zy));
                    i++;
                }
                
                let pixelIndex = (y * w + x) * 4;
                if (i === 40) {
                    data[pixelIndex + 3] = 0; // Transparent inside the set
                } else {
                    // Map the density and iteration to the color
                    let colorVal = (density / 40 + (i / 40)) % 1.0;
                    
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
        
        t += 40; 
        setTimeout(() => requestAnimationFrame(drawFractal), 60);
    }
    
    drawFractal();"""

# Replace the old script block
html = re.sub(r'let t = 0;.*?drawMandelbrot\(\);|let t = 0;.*?drawFractal\(\);', new_script, html, flags=re.DOTALL)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Nexus Genesis Fractal Engine applied.")
