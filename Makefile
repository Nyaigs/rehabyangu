# Usage: make mm apps=patients name=room_bed_assignment
.PHONY: mm chown-migrations
mm:
	docker exec rehabyangu_backend python manage.py makemigrations $(apps) --name $(name)
	$(MAKE) chown-migrations

chown-migrations:
	docker exec rehabyangu_backend sh -c 'chown -R 1000:1000 /app/*/migrations/'
