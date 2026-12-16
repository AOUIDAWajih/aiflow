up:
	docker compose up -d --build

down:
	docker compose down

test:
	docker compose run --rm backend pytest -p no:cacheprovider

lint:
	docker compose run --rm backend sh -c "ruff check . && mypy app"
