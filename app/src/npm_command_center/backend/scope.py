"""Server-side data scope for every API call.

The app reads Lakebase with its own service principal, so it must decide per request which sales regions the caller
may see. It does NOT keep its own copy of the policy: it asks Unity Catalog, on behalf of the user, which regions the
UC row filter (`ops.region_filter`) lets them see. One policy, enforced in the lakehouse, Genie and the app.

Default is deny: no user token, no data (unless explicitly running locally with NPM_LOCAL_DEV_ALL_REGIONS=1).
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from dataclasses import dataclass
from typing import Annotated

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState
from fastapi import Depends, HTTPException

from .core import Dependencies
from .core._config import logger

ALL_REGIONS = ("Canada", "Central", "East", "West")
CATALOG = os.environ.get("NPM_CATALOG", "cedip_febar_catalog")
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "")
SCOPE_TTL_S = int(os.environ.get("NPM_SCOPE_TTL_S", "900"))
# Row-filtered table: what the caller can read from it IS their region scope.
SCOPE_SQL = f"SELECT DISTINCT sales_region FROM {CATALOG}.gold.fct_jbp_commitment WHERE sales_region IS NOT NULL"


@dataclass(frozen=True)
class Scope:
    email: str
    regions: tuple[str, ...]

    @property
    def all_regions(self) -> bool:
        return set(ALL_REGIONS) <= set(self.regions)

    def resolve(self, requested: str | None) -> list[str] | None:
        """Regions to filter on. None means no filter (caller sees every region)."""
        if requested:
            if requested not in self.regions:
                raise HTTPException(403, f"region {requested} is outside your access")
            return [requested]
        return None if self.all_regions else list(self.regions)


_cache: dict[str, tuple[float, Scope]] = {}
_lock = threading.Lock()


def _lookup(host: str, token: str, email: str) -> Scope:
    if not WAREHOUSE_ID:
        raise HTTPException(503, "DATABRICKS_WAREHOUSE_ID not configured")
    uw = WorkspaceClient(host=host, token=token, auth_type="pat")
    r = uw.statement_execution.execute_statement(warehouse_id=WAREHOUSE_ID, statement=SCOPE_SQL, wait_timeout="30s")
    if not r.status or r.status.state != StatementState.SUCCEEDED:
        err = r.status.error.message if r.status and r.status.error else str(r.status.state if r.status else "")
        logger.warning(f"scope lookup failed for {email}: {err[:200]}")
        raise HTTPException(503, "could not resolve your data access from Unity Catalog")
    regions = tuple(sorted(row[0] for row in (r.result.data_array if r.result and r.result.data_array else [])))
    logger.info(f"scope for {email}: {regions or 'none'}")
    return Scope(email=email, regions=regions)


def get_scope(headers: Dependencies.Headers, ws: Dependencies.Client) -> Scope:
    email = (headers.user_email or headers.user_name or headers.user_id or "").lower()
    if not headers.token:
        if os.environ.get("NPM_LOCAL_DEV_ALL_REGIONS") == "1":
            return Scope(email=email or "local-dev", regions=ALL_REGIONS)
        raise HTTPException(401, "no user identity on the request")
    token = headers.token.get_secret_value()
    key = email or hashlib.sha256(token.encode()).hexdigest()
    now = time.time()
    with _lock:
        hit = _cache.get(key)
    if hit and now - hit[0] < SCOPE_TTL_S:
        scope = hit[1]
    else:
        scope = _lookup(ws.config.host, token, email or key[:12])
        with _lock:
            _cache[key] = (now, scope)
    if not scope.regions:
        raise HTTPException(403, "you have no NorthPeak Media+ region access")
    return scope


ScopeDep = Annotated[Scope, Depends(get_scope)]
