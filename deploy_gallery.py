import os, shutil

src = "/storage/emulated/0/Pictures"
dest = "images"

files = [
    "image_90a8e082 (1).jpg", "image_fb7dbc81 (1).jpg", "image_900cbc4f (1).jpg", 
    "image_ce67ab7b (1).jpg", "image_57e3f423 (1).jpg", "image_949b0eed (1).jpg", 
    "image_9c9b061d (1).jpg", "image_dfa7d8ad (1).jpg", "image_d73930a6 (1).jpg", 
    "image_2760c41b (1).jpg", "image_5f09c0e1 (1).jpg", "image_c9c3fd68 (1).jpg", 
    "image_b4cd60b (1).jpg", "image_16fa93e4 (1).jpg", "image_4cd34478 (1).jpg", 
    "image_7033083b.jpg"
]

captions = [
    "Chapter 3: Observation", "Chapter 7: Fractal Observer", "Chapter 2: Magnetron Physics", 
    "Chapter 6: Information Architecture", "Chapter 5: Electromagnetic", "Chapter 1: Foundations", 
    "Chapter 4: Thermodynamics", "Chapter 8: Unified Systems", "Chapter 10: Thermodynamic Lab", 
    "Chapter 12: Cosmological Simulation", "Chapter 9: Experimental Methods", "Chapter 11: Magnetron Math", 
    "Magnetron Resonant Anode", "Magnetron Electromagnetic Resonance", "Chapter 13: Limitations", 
    "Chapter 14: Synthesis"
]

# 1. Copy Images
print("--- COPYING IMAGES ---")
for f in files:
    s = os.path.join(src, f)
    d = os.path.join(dest, f)
    if os.path.exists(s):
        shutil.copy2(s, d)
        print(f"✅ Copied: {f}")
    else:
        print(f"❌ MISSING: {f} (Check Pictures folder)")

# 2. Build Gallery HTML
html = '<h2 style="color:#4dd9ff; text-align:center; border-bottom:1px solid #30363d; padding-bottom:8px; margin-top:45px;">THE MAGNETRON & COSMOLOGICAL FRAMEWORK GALLERY</h2>\n<div class="md-gallery">\n'
for i, f in enumerate(files):
    c = captions[i]
    html += f'    <div class="md-cell"><img src="images/{f}" alt="{c}" loading="lazy"><p class="md-cap"><strong>{c}</strong></p></div>\n'
html += '</div>\n'

# 3. Inject Above Footer
print("\n--- INJECTING HTML ---")
with open('index.html', 'r') as file:
    content = file.read()

marker = '<footer style="text-align: center;'
if marker in content:
    content = content.replace(marker, html + '\n' + marker)
    with open('index.html', 'w') as file:
        file.write(content)
    print("✅ Gallery successfully injected above the footer!")
else:
    print("⚠️ Footer marker not found. Manual check required.")
