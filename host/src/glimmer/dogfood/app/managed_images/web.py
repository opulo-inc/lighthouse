# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Handles serving images from an image manager over HTTP
"""

from __future__ import annotations

from dataclasses import dataclass

from aiohttp import web

from .store import SupportsReadImage


@dataclass(slots=True, kw_only=True, frozen=True)
class Handlers:
    images: SupportsReadImage

    def routes(self) -> web.RouteTableDef:
        routes = web.RouteTableDef()
        routes.get("/managed-images/{ulid}")(self.get_image)
        routes.get("/managed-images")(self.list_images)
        return routes

    async def get_image(self, request: web.Request) -> web.StreamResponse:
        ulid = request.match_info["ulid"]

        try:
            ref = self.images.get_image_ref(ulid)
        except KeyError as err:
            raise web.HTTPNotFound(text=f"Image {ulid} not found") from err
        except ValueError as err:
            raise web.HTTPBadRequest(text="Invalid ULID") from err
        except RuntimeError as err:
            raise web.HTTPServerError(text=f"Internal error: {err!s}") from err

        if not ref.path.exists():
            raise web.HTTPNotFound(text=f"Image {ulid} not found on disk, expected at {ref.path!s}")

        cache_headers = {
            "cache-control": "max-age=31536000, immutable",
        }

        return web.FileResponse(
            ref.path,
            headers=cache_headers,
        )

    async def list_images(self, request: web.Request) -> web.Response:
        data = [str(ref.ulid) for ref in self.images.list_images()]
        return web.json_response(data)
