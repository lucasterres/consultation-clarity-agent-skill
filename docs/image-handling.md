# Image Handling

Accepted report-processing formats are JPEG, PNG, WebP, and TIFF. `prepare_images.py` corrects EXIF orientation, preserves proportions, resizes only when necessary, converts to RGB, compresses, and removes EXIF metadata from a new copy. It never modifies the original or automatically crops the clinical area.

Each selected image has JSON provenance, verification, date or unknown-date status, subject/body region, side, patient description, cautious visible features, privacy review, and an inclusion flag. Captions state that the image is patient supplied and not clinically interpreted. Known dates control chronology; unknown dates are placed last. Reports use no more than four images per page by default.

Before inclusion, the user should review faces, names, addresses, identity cards, prescription labels, record numbers, QR codes, barcodes, registration plates, screens, and contextual home or workplace details. The workflow warns and offers exclusion or a privacy-reduced copy. It never silently alters a clinically relevant region and never guarantees anonymity.

Visible descriptions must be simple and non-diagnostic. “Visible redness appears present” is acceptable. “This proves an infection” is not. The project does not add generated clinical images, fake before-and-after comparisons, generic anatomy diagrams, foot drawings, body silhouettes, or symptom maps by default.
