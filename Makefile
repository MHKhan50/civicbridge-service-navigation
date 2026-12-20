.PHONY: install test lint format run docker

install:
	python -m pip install "pytest>=7.4" -r requirements-dev.txt
	python -m pip install -e .

test:
	python -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

run:
	civicbridge --help

docker:
	docker build -t civicbridge-service-navigation .
	docker run --rm civicbridge-service-navigation
