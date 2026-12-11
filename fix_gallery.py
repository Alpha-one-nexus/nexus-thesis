import re

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# The perfectly ordered HTML block for the gallery
ordered_gallery = """<div style="display:block; max-width:1000px; margin:0 auto; padding:0 15px;">
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_949b0eed (1).jpg" alt="Chapter 1 — Foundations of the Nexus Framework" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 1 — Foundations of the Nexus Framework</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_900cbc4f (1).jpg" alt="Chapter 2 — Magnetron Physics & Conceptual Foundation" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 2 — Magnetron Physics & Conceptual Foundation</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_90a8e082 (1).jpg" alt="Chapter 3 — Observation & Cosmic Structure" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 3 — Observation & Cosmic Structure</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_9c9b061d (1).jpg" alt="Chapter 4 — Thermodynamics & Energy Conservation" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 4 — Thermodynamics & Energy Conservation</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_57e3f423 (1).jpg" alt="Chapter 5 — Electromagnetic Resonance & RAP" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 5 — Electromagnetic Resonance & RAP</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_ce67ab7b (1).jpg" alt="Chapter 6 — Information Architecture & Provenance" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 6 — Information Architecture & Provenance</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_fb7dbc81 (1).jpg" alt="Chapter 7 — The Fractal Observer Theorem" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 7 — The Fractal Observer Theorem</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_dfa7d8ad (1).jpg" alt="Chapter 8 — The Nexus Unified Systems Model" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 8 — The Nexus Unified Systems Model</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_5f09c0e1 (1).jpg" alt="Chapter 9 — Experimental Methods & Data Integrity" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 9 — Experimental Methods & Data Integrity</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_d73930a6 (1).jpg" alt="Chapter 10 — The Nexus Thermodynamic Laboratory" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 10 — The Nexus Thermodynamic Laboratory</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_c9c3fd68 (1).jpg" alt="Chapter 11 — The Magnetron Hypothesis: Mathematical Formulation" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 11 — The Magnetron Hypothesis: Mathematical Formulation</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_2760c41b (1).jpg" alt="Chapter 12 — Cosmological Simulation & Observation" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 12 — Cosmological Simulation & Observation</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_4cd34478 (1).jpg" alt="Chapter 13 — Limitations, Open Questions & Reproducibility" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 13 — Limitations, Open Questions & Reproducibility</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_7033083b.jpg" alt="Chapter 14 — Synthesis & Complete 14-Chapter Roadmap" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Chapter 14 — Synthesis & Complete 14-Chapter Roadmap</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_b4cd60b (1).jpg" alt="Magnetron — Resonant Anode & Field Geometry" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Magnetron — Resonant Anode & Field Geometry</p>
  </div>
  <div style="width:100%; margin:40px 0; text-align:center;">
    <img src="images/image_16fa93e4 (1).jpg" alt="Magnetron — Electromagnetic Resonance Model" loading="lazy" style="width:100% !important; max-width:1000px; height:auto; border-radius:12px; border:1px solid #30363d; box-shadow:0 0 30px rgba(77,217,255,0.15); display:block; margin:0 auto;">
    <p style="color:#4dd9ff; font-weight:bold; font-size:1.05em; margin:14px auto 8px auto; max-width:820px; text-align:center;">Magnetron — Electromagnetic Resonance Model</p>
  </div>
</div>"""

# Find the start of the gallery and the start of the footer
start_marker = '<div style="display:block; max-width:1000px; margin:0 auto; padding:0 15px;">'
end_marker = '<footer style="text-align: center;'

start_idx = html.find(start_marker)
end_idx = html.find(end_marker)

if start_idx != -1 and end_idx != -1:
    new_html = html[:start_idx] + ordered_gallery + '\n' + html[end_idx:]
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(new_html)
    print("Gallery reordered successfully.")
else:
    print("Could not find markers. No changes made.")
