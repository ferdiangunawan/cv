TECTONIC := tectonic --only-cached --untrusted --outdir Result

.PHONY: sync build build-mobile build-se build-mobile-backend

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

build-mobile-backend:
	@$(TECTONIC) Result/CV_Ferdian_Gunawan_Mobile_Backend.tex
	@cp Result/CV_Ferdian_Gunawan_Mobile_Backend.pdf CV_Ferdian_Gunawan_Mobile_Backend.pdf
	@$(MAKE) sync

build: build-mobile build-se build-mobile-backend
