from __future__ import annotations

from datetime import date as _date, datetime as _datetime
from urllib.parse import quote

from typing import Any, Dict, Optional

from .endpoints import rest_path
from .errors import DbServiceError
from .utils import apply_options, json_to_dataframe, parse_timestamp_like, validate_required_string

ReturnAs = str  # "pykx" | "pandas" | "json"


def query_simple(
    session,
    *,
    table: str,
    startTS: Optional[Any] = None,
    endTS: Optional[Any] = None,
    inputTZ: Optional[str] = None,
    outputTZ: Optional[str] = None,
    outputTZCols: Optional[Any] = None,
    filter: Optional[Any] = None,
    groupBy: Optional[Any] = None,
    agg: Optional[Any] = None,
    fill: Optional[Any] = None,
    temporality: Optional[Any] = None,
    sortCols: Optional[Any] = None,
    limit: Optional[int] = None,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    labels: Optional[Dict[str, Any]] = None,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    **options: Any,
) -> Any:
    validate_required_string(table, "table")
    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload = {"table": table}
    if startTS is not None:
        payload["startTS"] = startTS
    if endTS is not None:
        payload["endTS"] = endTS
    if inputTZ is not None:
        payload["inputTZ"] = inputTZ
    if outputTZ is not None:
        payload["outputTZ"] = outputTZ
    if outputTZCols is not None:
        payload["outputTZCols"] = outputTZCols
    if filter is not None:
        payload["filter"] = filter
    if groupBy is not None:
        payload["groupBy"] = groupBy
    if agg is not None:
        payload["agg"] = agg
    if fill is not None:
        payload["fill"] = fill
    if temporality is not None:
        payload["temporality"] = temporality
    if sortCols is not None:
        payload["sortCols"] = sortCols
    if limit is not None:
        payload["limit"] = limit
    _add_routing(session, payload, assembly, scope, labels)
    apply_options(payload, options)

    if session.mode == "rest":
        if "startTS" in payload:
            payload["startTS"] = _to_rest_timestamp(payload["startTS"])
        if "endTS" in payload:
            payload["endTS"] = _to_rest_timestamp(payload["endTS"])
        path = rest_path(session.options, "query_simple")
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")
        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp

        if return_as == "json":
            return payload_part
        if return_as == "pandas":
            try:
                import pandas as pd
            except Exception as e:
                raise DbServiceError("pandas is required for return_as='pandas'") from e
            return json_to_dataframe(pd, payload_part)
        raise DbServiceError("Unexpected return_as value")

    # qIPC
    try:
        import pykx as kx
    except Exception as e:
        raise DbServiceError("pykx is required for qipc mode. Install it to use qIPC.") from e

    args: Dict[str, Any] = dict(payload)
    args["table"] = kx.SymbolAtom(table)
    if startTS is not None:
        args["startTS"] = kx.toq(parse_timestamp_like(startTS))
    if endTS is not None:
        args["endTS"] = kx.toq(parse_timestamp_like(endTS))
    _qipc_routing(args)

    api = _lookup_qipc_api(session, "query_simple")
    res = session._qipc.request(api, args=args)
    header, table_obj = _split_qipc_response(res)
    converted = _convert_result(table_obj, return_as)

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def query_preview(
    session,
    *,
    table: str,
    startTS: Optional[Any] = None,
    endTS: Optional[Any] = None,
    limit: Optional[int] = None,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    labels: Optional[Dict[str, Any]] = None,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    **options: Any,
) -> Any:
    validate_required_string(table, "table")
    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload = {"table": table}
    if startTS is not None:
        payload["startTS"] = startTS
    if endTS is not None:
        payload["endTS"] = endTS
    if limit is not None:
        payload["limit"] = limit
    _add_routing(session, payload, assembly, scope, labels)
    apply_options(payload, options)

    if session.mode == "rest":
        if "startTS" in payload:
            payload["startTS"] = _to_rest_timestamp(payload["startTS"])
        if "endTS" in payload:
            payload["endTS"] = _to_rest_timestamp(payload["endTS"])
        path = rest_path(session.options, "query_preview")
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")
        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp

        if return_as == "json":
            return payload_part
        if return_as == "pandas":
            try:
                import pandas as pd
            except Exception as e:
                raise DbServiceError("pandas is required for return_as='pandas'") from e
            return json_to_dataframe(pd, payload_part)
        raise DbServiceError("Unexpected return_as value")

    # qIPC
    try:
        import pykx as kx
    except Exception as e:
        raise DbServiceError("pykx is required for qipc mode. Install it to use qIPC.") from e

    args: Dict[str, Any] = dict(payload)
    args["table"] = kx.SymbolAtom(table)
    if startTS is not None:
        args["startTS"] = kx.toq(parse_timestamp_like(startTS))
    if endTS is not None:
        args["endTS"] = kx.toq(parse_timestamp_like(endTS))
    _qipc_routing(args)

    api = _lookup_qipc_api(session, "query_preview")
    res = session._qipc.request(api, args=args)
    header, table_obj = _split_qipc_response(res)
    converted = _convert_result(table_obj, return_as)

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def query_sql(
    session,
    query: str,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    *,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    **options: Any,
) -> Any:
    # The service ignores labels on SQL requests, so sending them would query the wrong assemblies.
    if options.pop("labels", None):
        raise TypeError(
            "query_sql() does not take labels. Route SQL with assembly or scope, "
            "or filter on a label_<name> column in the query."
        )
    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload: Dict[str, Any] = {"query": query}
    _add_routing(session, payload, assembly, scope)
    apply_options(payload, options)

    if session.mode == "rest":
        path = rest_path(session.options, "query_sql")
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")

        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp

        if return_as == "json":
            return payload_part
        if return_as == "pandas":
            try:
                import pandas as pd
            except Exception as e:
                raise DbServiceError("pandas is required for return_as='pandas'") from e
            return json_to_dataframe(pd, payload_part)
        raise DbServiceError("Unexpected return_as value")

    _qipc_routing(payload)
    api = _lookup_qipc_api(session, "query_sql")
    res = session._qipc.request(api, args=payload)
    header, table_obj = _split_qipc_response(res)
    converted = _convert_result(table_obj, return_as)

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def query_q(
    session,
    query: str,
    agg: Optional[str] = None,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    *,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    labels: Optional[Dict[str, Any]] = None,
    **options: Any,
) -> Any:
    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload: Dict[str, Any] = {"query": query}
    if agg is not None:
        payload["agg"] = agg
    _add_routing(session, payload, assembly, scope, labels)
    apply_options(payload, options)

    if session.mode == "rest":
        path = rest_path(session.options, "query_q")
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")

        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp

        if return_as == "json":
            return payload_part
        if return_as == "pandas":
            try:
                import pandas as pd
            except Exception as e:
                raise DbServiceError("pandas is required for return_as='pandas'") from e
            return json_to_dataframe(pd, payload_part)
        raise DbServiceError("Unexpected return_as value")

    _qipc_routing(payload)
    api = _lookup_qipc_api(session, "query_q")
    res = session._qipc.request(api, args=payload)
    header, table_obj = _split_qipc_response(res)
    converted = _convert_result(table_obj, return_as)

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def _add_routing(
    session,
    payload: Dict[str, Any],
    assembly: Optional[str],
    scope: Optional[Dict[str, Any]],
    labels: Optional[Dict[str, Any]] = None,
) -> None:
    """Add the ``scope`` and ``labels`` request fields that route a query.

    ``assembly`` is sent as ``scope.assembly`` and overrides an assembly named in
    ``scope``. The session assembly is only a default: it is used when the call
    passes no ``assembly``, ``scope`` or ``labels``, so a query by label, or by a
    scope without an assembly, is not confined to it.
    """
    scope = dict(scope or {})
    if assembly is not None:
        scope["assembly"] = assembly
    elif not scope and not labels and session.assembly is not None:
        scope["assembly"] = session.assembly
    if scope:
        payload["scope"] = scope
    if labels:
        payload["labels"] = labels


def _qipc_routing(args: Dict[str, Any]) -> None:
    """Convert ``scope`` and ``labels`` to symbol dictionaries for qIPC, in place.

    The gateway casts them from strings only for HTTP requests.
    """
    fields = args.keys() & {"scope", "labels"}
    if fields:
        import pykx as kx

        for field in fields:
            args[field] = kx.toq(args[field])


def udf(
    session,
    name: str,
    params: Optional[Dict[str, Any]] = None,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    *,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    labels: Optional[Dict[str, Any]] = None,
) -> Any:
    if not isinstance(name, str) or not name:
        raise TypeError("name must be a non-empty string, e.g. 'fsi/getTicks'")
    if name[0] in "/." or ".." in name.split("/"):
        raise ValueError("name must be a REST path such as 'fsi/getTicks', without a leading '/' or '.'")
    if params is not None and not isinstance(params, dict):
        raise TypeError("params must be a dictionary of UDF arguments")

    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload: Dict[str, Any] = dict(params or {})
    _add_routing(session, payload, assembly, scope, labels)

    if session.mode == "rest":
        if "startTS" in payload:
            payload["startTS"] = _to_rest_timestamp(payload["startTS"])
        if "endTS" in payload:
            payload["endTS"] = _to_rest_timestamp(payload["endTS"])

        path = rest_path(session.options, "udf", name=quote(name, safe="/"))
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")
        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp

        if return_as == "json":
            return payload_part
        try:
            import pandas as pd
        except Exception as e:
            raise DbServiceError("pandas is required for return_as='pandas'") from e
        return json_to_dataframe(pd, payload_part)

    # qIPC
    try:
        import pykx as kx
    except Exception as e:
        raise DbServiceError("pykx is required for qipc mode. Install it to use qIPC.") from e

    args: Dict[str, Any] = dict(payload)
    if "table" in args and isinstance(args["table"], str):
        args["table"] = kx.SymbolAtom(args["table"])
    if "startTS" in args:
        args["startTS"] = kx.toq(parse_timestamp_like(args["startTS"]))
    if "endTS" in args:
        args["endTS"] = kx.toq(parse_timestamp_like(args["endTS"]))
    _qipc_routing(args)

    # convert REST path ("ns/fn") to qIPC path (".ns.fn")
    api = "." + name.replace("/", ".")
    res = session._qipc.request(api, args=args)
    header, table_obj = _split_qipc_response(res)
    converted = _convert_result(table_obj, return_as)

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def get_meta(
    session,
    return_as: Optional[ReturnAs] = None,
    unwrap: bool = True,
    *,
    assembly: Optional[str] = None,
    scope: Optional[Dict[str, Any]] = None,
    labels: Optional[Dict[str, Any]] = None,
) -> Any:
    if return_as is None:
        if session.mode == "rest":
            return_as = "pykx" if bool(getattr(session, "pykx_licensed", False)) else "json"
        else:
            return_as = "pykx"
    if return_as not in ("pykx", "pandas", "json"):
        raise ValueError("return_as must be one of: 'pykx', 'pandas', 'json'")

    payload: Dict[str, Any] = {}
    _add_routing(session, payload, assembly, scope, labels)

    if session.mode == "rest":
        path = rest_path(session.options, "get_meta")
        if return_as == "pykx":
            return _rest_query_binary(session, path=path, payload=payload, unwrap=unwrap)
        resp = session._rest.request("POST", path, json_body=payload, accept="application/json")
        if not unwrap:
            return resp

        payload_part = resp.get("payload") if isinstance(resp, dict) else resp
        if not isinstance(payload_part, dict):
            raise DbServiceError("Unexpected getMeta response: expected a dictionary of tables.")
        if return_as == "json":
            return payload_part
        try:
            import pandas as pd
        except Exception as e:
            raise DbServiceError("pandas is required for return_as='pandas'") from e
        return {name: json_to_dataframe(pd, rows) for name, rows in payload_part.items()}

    # qIPC
    _qipc_routing(payload)
    api = _lookup_qipc_api(session, "get_meta")
    res = session._qipc.request(api, args=payload)
    header, meta = _split_qipc_response(res)
    converted = _convert_meta(meta, return_as, bool(getattr(session, "pykx_licensed", False)))

    if unwrap:
        return converted
    return {"header": header, "payload": converted}


def _convert_meta(meta: Any, return_as: ReturnAs, pykx_licensed: bool) -> Any:
    """Convert a getMeta payload (a q dictionary of tables) to the requested format.

    ``pandas`` returns ``{name: DataFrame}``. ``json`` returns ``{name: [records]}``, the
    same shape as the REST JSON response: it is serialised with q's ``.j.j`` when PyKX is
    licensed, and otherwise built from the pandas conversion of each table.
    """
    if return_as == "pykx":
        return meta
    try:
        # Pair keys with values rather than indexing by key: lookups by key run q code,
        # which an unlicensed PyKX refuses. This also checks the payload is a dictionary.
        tables = {str(k.py() if hasattr(k, "py") else k): v for k, v in zip(meta.keys(), meta.values())}
    except Exception as e:
        raise DbServiceError("Unexpected getMeta response: expected a dictionary of tables.") from e

    try:
        if return_as == "pandas":
            return {name: tbl.pd() for name, tbl in tables.items()}
        if pykx_licensed:
            import json

            import pykx as kx

            return json.loads(kx.q(".j.j", meta).py())
        return {name: _to_json_safe(tbl.pd().to_dict(orient="records")) for name, tbl in tables.items()}
    except Exception as e:
        raise DbServiceError(f"Failed to convert getMeta response to {return_as}") from e


def _split_qipc_response(res: Any) -> tuple[Any, Any]:
    """Split a qIPC or REST binary response, ``[header; payload]``, into its two parts.

    Only a two-item general list (a Python list or tuple, or a PyKX object of q type 0) is split;
    anything else, such as a two-key dictionary, is returned whole as the payload, with no header.
    The list is unpacked rather than indexed: indexing a PyKX object runs q code,
    which an unlicensed PyKX refuses.
    """
    if (isinstance(res, (list, tuple)) or getattr(res, "t", None) == 0) and len(res) == 2:
        header, payload = res
        return header, payload
    return None, res


def _lookup_qipc_api(session, name: str) -> str:
    apis = session.options.get("qipc_apis", {})
    api = apis.get(name)
    if not api:
        raise DbServiceError(f"qIPC is not supported for '{name}'. Use REST mode for this call.")
    return api


def _convert_result(table_obj: Any, return_as: ReturnAs) -> Any:
    if return_as == "pykx":
        return table_obj
    try:
        pd_obj = table_obj.pd()
    except Exception as e:
        if return_as == "pandas":
            raise DbServiceError("Failed to convert result to pandas object") from e
        raise DbServiceError("Failed to convert result to JSON (pandas conversion failed)") from e

    # Some qIPC responses can arrive as a 2-element series: [header, payload].
    # In that case, use payload for downstream conversion.
    try:
        if hasattr(pd_obj, "iloc") and hasattr(pd_obj, "index") and len(pd_obj) >= 2:
            first = pd_obj.iloc[0]
            if isinstance(first, dict) and ("rc" in first or "api" in first):
                pd_obj = pd_obj.iloc[1]
    except Exception:
        pass

    if return_as == "pandas":
        return pd_obj

    # JSON conversion path: support both DataFrame and Series outputs from .pd()
    if hasattr(pd_obj, "to_dict"):
        if hasattr(pd_obj, "columns"):
            return _to_json_safe(pd_obj.to_dict(orient="records"))
        return _to_json_safe(pd_obj.to_dict())
    raise DbServiceError("Failed to convert result to JSON (unsupported pandas object)")


def _to_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except Exception:
            return str(value)
    if isinstance(value, list):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, tuple):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:
            pass
    if hasattr(value, "item"):
        try:
            return _to_json_safe(value.item())
        except Exception:
            pass
    return str(value)


def _rest_query_binary(session, *, path: str, payload: Dict[str, Any], unwrap: bool) -> Any:
    raw = session._rest.request(
        "POST",
        path,
        json_body=payload,
        accept="application/octet-stream",
        expect_json=False,
    )
    obj = _decode_octet_stream(raw)
    header, payload_obj = _split_qipc_response(obj)
    if unwrap:
        return payload_obj
    return {"header": header, "payload": payload_obj}


def _decode_octet_stream(raw: Any) -> Any:
    try:
        import pykx as kx
    except Exception as e:
        raise DbServiceError("pykx is required to decode application/octet-stream responses.") from e

    if not isinstance(raw, (bytes, bytearray)):
        raise DbServiceError("Expected binary response bytes for application/octet-stream.")

    if hasattr(kx, "deserialize"):
        try:
            return kx.deserialize(bytes(raw))
        except Exception:
            pass

    try:
        return kx.q("{-9!x}", bytes(raw))
    except Exception as e:
        raise DbServiceError("Failed to decode binary query response from REST.") from e


def _to_rest_timestamp(x: Any) -> Any:
    if isinstance(x, _datetime):
        return x.strftime("%Y.%m.%dD%H:%M:%S.%f")[:-3]
    if isinstance(x, _date):
        return x.strftime("%Y.%m.%d")
    return x
