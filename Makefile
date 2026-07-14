PYTHON ?= python3
SKILL_DIR := skills/consultation-clarity
HEADACHE := examples/synthetic-headache-case.json
SHOULDER := examples/synthetic-shoulder-case.json

.PHONY: test check examples clean

test:
	$(PYTHON) -m unittest discover -s tests -v

check:
	$(PYTHON) $(SKILL_DIR)/scripts/check_skill.py $(SKILL_DIR)
	$(PYTHON) $(SKILL_DIR)/scripts/validate_record.py $(HEADACHE)
	$(PYTHON) $(SKILL_DIR)/scripts/validate_record.py $(SHOULDER)

examples: check
	$(PYTHON) examples/attachments/generate_fixtures.py
	$(PYTHON) $(SKILL_DIR)/scripts/render_report.py $(HEADACHE) --output-dir examples/generated/headache --pdf --docx --overwrite
	$(PYTHON) $(SKILL_DIR)/scripts/render_report.py $(SHOULDER) --output-dir examples/generated/shoulder --pdf --docx --include-images --overwrite

clean:
	rm -rf build __pycache__ tests/__pycache__
