PYTHON ?= python3
SKILL_DIR := skills/consultation-clarity
HEADACHE := examples/synthetic-headache-case.json
SHOULDER := examples/synthetic-shoulder-case.json
PROVIDERS := examples/synthetic-provider-options.json

.PHONY: test check examples clean

test:
	$(PYTHON) -m unittest discover -s tests -v

check:
	$(PYTHON) $(SKILL_DIR)/scripts/check_skill.py $(SKILL_DIR)
	$(PYTHON) $(SKILL_DIR)/scripts/validate_record.py $(HEADACHE)
	$(PYTHON) $(SKILL_DIR)/scripts/validate_record.py $(SHOULDER)
	$(PYTHON) $(SKILL_DIR)/scripts/provider_finder.py validate $(PROVIDERS)

examples: check
	$(PYTHON) examples/attachments/generate_fixtures.py
	$(PYTHON) $(SKILL_DIR)/scripts/render_report.py $(HEADACHE) --output-dir examples/generated/headache --pdf --docx --overwrite
	$(PYTHON) $(SKILL_DIR)/scripts/render_report.py $(SHOULDER) --output-dir examples/generated/shoulder --pdf --docx --include-images --overwrite
	$(PYTHON) $(SKILL_DIR)/scripts/render_provider_options.py $(PROVIDERS) --output-dir examples/generated/providers --pdf --docx --overwrite

clean:
	rm -rf build __pycache__ tests/__pycache__
