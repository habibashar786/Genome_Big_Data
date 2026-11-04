FROM genomeflow-api:latest
USER root
COPY wheels/ /tmp/review-wheels/
RUN pip install --no-index --no-deps /tmp/review-wheels/*.whl && pip check && rm -rf /tmp/review-wheels
COPY api/ /app/api/
COPY requirements-api.lock.txt /app/requirements-api.lock.txt
USER appuser
