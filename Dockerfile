FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /opt/optionlab
COPY requirements-linux.txt .
RUN pip install --no-cache-dir -c requirements-linux.txt numpy scipy
COPY pyproject.toml README.md ./
COPY src src
RUN pip wheel --no-deps -w /opt/wheels . && pip install --no-cache-dir --no-deps /opt/wheels/*.whl && pip check
RUN useradd --uid 10001 --create-home researcher
USER researcher
ENTRYPOINT ["optionlab"]
CMD ["--help"]

FROM runtime AS test
USER root
COPY tests tests
RUN pip install --no-cache-dir -c requirements-linux.txt QuantLib pytest ruff
USER researcher
RUN ruff check --no-cache src tests && ruff format --check --no-cache src tests && python -m pytest -q -p no:cacheprovider
