TECTONIC := tectonic --only-cached --untrusted --outdir Result

.PHONY: sync build build-mobile build-se build-engineer

sync:
	@./scripts/sync_cvs.sh

build-mobile:
	@$(TECTONIC) Result/CV_Ferdian_Gunawan_mobile.tex
	@cp Result/CV_Ferdian_Gunawan_mobile.pdf CV_Ferdian_Gunawan_mobile.pdf
	@$(MAKE) sync

build-se:
	@$(TECTONIC) Result/CV_Ferdian_Gunawan_software_engineer.tex
	@cp Result/CV_Ferdian_Gunawan_software_engineer.pdf CV_Ferdian_Gunawan_software_engineer.pdf
	@$(MAKE) sync

build-engineer:
	@$(TECTONIC) Result/CV_Ferdian_Gunawan_Engineer.tex
	@mv Result/CV_Ferdian_Gunawan_Engineer.pdf Result/CV_Ferdian_Gunawan_IoT.pdf
	@cp Result/CV_Ferdian_Gunawan_IoT.pdf CV_Ferdian_Gunawan_IoT.pdf
	@rm -f CV_Ferdian_Gunawan_Engineer.pdf
	@$(MAKE) sync

build: build-mobile build-se build-engineer
