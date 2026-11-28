# SIA API Workflow Kit - all-in-one training environment
# Everything inside: three training APIs, the Postman collection + environments,
# the 30-record data file, the OpenAPI contract, and Newman with htmlextra.
#
#   docker run -p 8765:8765 -p 8766:8766 -p 8767:8767 ghcr.io/sbparimi/sia-api-kit
#   docker run ghcr.io/sbparimi/sia-api-kit --test

FROM node:22-bookworm-slim AS newman
RUN npm install -g newman@6.2.3 newman-reporter-htmlextra@1.23.1

FROM python:3.12-slim
COPY --from=node:22-bookworm-slim /usr/local/ /usr/local/
COPY --from=newman /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=newman /usr/local/bin/newman /usr/local/bin/newman

WORKDIR /kit
COPY . /kit

# The APIs bind to loopback by design; inside a container they must listen on
# all interfaces so published ports are reachable from the host.
RUN sed -i "s/('127.0.0.1',/('0.0.0.0',/" servers/*.py \
 && python3 -m py_compile start.py servers/*.py \
 && newman --version

EXPOSE 8765 8766 8767

ENTRYPOINT ["python3", "start.py"]
# default: serve the three APIs until stopped; `docker run <image> --test`
# starts them, runs the Newman suite, writes reports and exits.
CMD []
