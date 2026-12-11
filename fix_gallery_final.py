import os

files = [
    "image_90a8e082 (1).jpg", "image_fb7dbc81 (1).jpg", "image_900cbc4f (1).jpg",
    "image_ce67ab7b (1).jpg", "image_57e3f423 (1).jpg", "image_949b0eed (1).jpg",
    "image_9c9b061d (1).jpg", "image_dfa7d8ad (1).jpg", "image_d73930a6 (1).jpg",
    "image_2760c41b (1).jpg", "image_5f09c0e1 (1).jpg", "image_c9c3fd68 (1).jpg",
    "image_b4cd60b (1).jpg", "image_16fa93e4 (1).jpg", "image_4cd34478 (1).jpg",
    "image_7033083b.jpg"
]

captions = [
    "Chapter 3 — Observation & Cosmic Structure",
    "Chapter 7 — The Fractal Observer Theorem",
    "Chapter 2 — Magnetron Physics & Conceptual Foundation",
    "Chapter 6 — Information Architecture & Provenance",
    "Chapter 5 — Electromagnetic Resonance & RAP",
    "Chapter 1 — Foundations of the Nexus Framework",
    "Chapter 4 — Thermodynamics & Energy Conservation",
    "Chapter 8 — The Nexus Unified Systems Model",
    "Chapter 10 — The Nexus Thermodynamic Laboratory",
    "Chapter 12 — Cosmological Simulation & Observation",
    "Chapter 9 — Experimental Methods & Data Integrity",
    "Chapter 11 — The Magnetron Hypothesis: Mathematical Formulation",
    "Magnetron — Resonant Anode & Field Geometry",
    "Magnetron — Electromagnetic Resonance Model",
    "Chapter 13 — Limitations, Open Questions & Reproducibility",
    "Chapter 14 — Synthesis & Complete 14-Chapter Roadmap"
]

with open('index.html', 'r') as fh:
    content = fh.read()

# Find the footer
footer_idx = content.find('<footer')
if footer_idx == -1:
    print("❌ Footer not found! Aborting.")
    exit()

# Find the start of the gallery by looking backwards from the footer for "MAGNETRON"
search_area = content[:footer_idx]
magnetron_idx = search_area.rfind('MAGNETRON')
if magnetron_idx == -1:
    print("❌ Gallery not found! Aborting.")
    exit()

# Find the <h2> tag that holds this title
h2_start = search_area.rfind('<h2', 0, magnetron_idx)
if h2_start == -1:
    print("❌ H2 tag not found! Aborting.")
    exit()

# Build the new, clean, single-column gallery (NO grid classes, pure inline styles)
gallery = '<h2 style="color:#4dd9ff; text-align:center; border-bottom:1px solid #30363d; padding-bottom:8px; margin-top:45px;">THE MAGNETRON &amp; COSMOLOGICAL FRAMEWORK GALLERY</h2>\n'
gallery += '<div style="display:block; max-width:1000px; margin:0 auto; padding:0 15px;">\n'

for f, c in zip(files, captions):
    gallery += '  <div style="width:100%; margin:40px 0; text-align:center;">\n'
    # Added !important to width and display to force override any site-wide grid CSS
    gallery += f'    <img src="images/{f}" alt="{c}" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">\n'
    gallery += f'    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">{c}</p>\n'
    gallery += '  </div>\n'

gallery += '</div>\n'

# Splice the new gallery in
new_content = content[:h2_start] + gallery + content[footer_idx:]

with open('index.html', 'w') as fh:
    fh.write(new_content)

print("✅ Gallery successfully rebuilt! Single column, full width, no duplicates.")
