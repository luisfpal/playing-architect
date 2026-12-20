# playing-architect. Needs: python3, uv (https://docs.astral.sh/uv/), node 20+ (only for optimize).
GLB      := build/house.glb
GLB_URL  ?= https://github.com/luisfpal/playing-architect/releases/download/v1.3/house.glb
UVPW     := uv run --no-project --python 3.12 --with playwright
PORT     ?= 8080

.PHONY: all glb serve test viewer-test interact-test optimize split site deploy clean

all: glb test

# The scene is a release asset, not a git object.
glb: $(GLB)
$(GLB):
	mkdir -p build && curl -fL --retry 3 -o $@ $(GLB_URL)

# Local preview with the same server as production (gzip + ETag): http://127.0.0.1:$(PORT)/
serve: site
	cd build/site && python3 ../../deploy/serve.py $(PORT)

# Headless Chromium drives the real viewer with real key, mouse and touch input.
test: viewer-test interact-test

viewer-test: $(GLB)
	$(UVPW) playwright install chromium
	$(UVPW) python viewer/test_motion.py
	$(UVPW) python viewer/test_viewer.py
	$(UVPW) python viewer/test_sink.py
	$(UVPW) python viewer/test_touch.py
	$(UVPW) python viewer/test_ladder.py
	$(UVPW) python viewer/test_cistern.py
	$(UVPW) python viewer/test_seat.py
	uv run --no-project --python 3.12 --with pillow --with numpy python tools/luminance.py

interact-test: $(GLB)
	$(UVPW) python viewer/test_interact.py

# Web copy of a raw Blender export: same triangles and nodes, meshopt + WebP (colour q90, normal/roughness lossless). RAW=path/to/raw.glb
optimize:
	cd tools/web && npm ci --no-audit --no-fund --silent
	WEB_LOSSY=90 node tools/web/optimize.mjs $(RAW) $(GLB)

# Staged split for fast mobile loading: house walks first, parked cars load right after in the background.
split: $(GLB)
	cd tools/web && npm ci --no-audit --no-fund --silent
	node tools/web/split_stages.mjs $(GLB) build/split

# Static site: landing page + viewer + staged scene (+ .gz copies the server sends to browsers that accept gzip).
site: $(GLB)
	rm -rf build/site && mkdir -p build/site/build
	cp site/index.html site/base.css build/site/
	cp -R viewer build/site/viewer && rm -rf build/site/viewer/test_*.py build/site/viewer/__pycache__
	if [ -f build/split/house.glb ] && [ -f build/split/cars.glb ]; then \
	  cp build/split/house.glb build/split/cars.glb build/site/build/; \
	else \
	  cp $(GLB) build/site/build/house.glb; \
	fi
	mkdir -p build/site/assets && cp -R assets/hdri build/site/assets/hdri
	find build/site -type f \( -name '*.html' -o -name '*.js' -o -name '*.css' -o -name '*.json' -o -name '*.glb' -o -name '*.wasm' -o -name '*.hdr' \) -exec gzip -kf9 {} \;
	find build/site -name '*.gz' -exec touch {} +   # serve.py sends FILE.gz only when it is not older than FILE

# Copy the site to a server and (re)start its systemd user unit. HOST=user@server DIR=playing_architect_site PORT=8780
deploy: site  ## DEPLOY_PORT defaults to 8780 (PORT is the local preview port)
	HOST=$(HOST) DIR=$(DIR) PORT=$(or $(DEPLOY_PORT),8780) deploy/deploy.sh

clean:
	rm -rf build/site build/r5_shots build/r9 build/r10 build/*.html
