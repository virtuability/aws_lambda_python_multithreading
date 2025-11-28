SHELL=/bin/bash

install:
	pipenv install --dev

deploy: install
	pipenv run cdk deploy --all

source_obj:
	yes "This is a line of text" 2>/dev/null | head -c 100000000 > source_obj

.PHONY: install deploy