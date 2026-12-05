.PHONY: build test run stop

IMAGE ?= agriconnect-api:local

build:
	docker build --target runtime -t $(IMAGE) .

test:
	docker build --target test -t agriconnect-api:test .
	docker run --rm agriconnect-api:test

run: build
	./scripts/run-local.sh

stop:
	./scripts/stop-local.sh
