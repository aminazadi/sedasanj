from __future__ import annotations

import hashlib
import json
import math
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import operational_tenant_ids, session_scope
from app.models import Call, CallInsight, Transcript
from app.services.ai_usage import record_usage
from app.services.apache_age import execute_cypher
from app.services.ninerouter import BIFROST, direct_client, is_direct
from app.services.platform import AISERVICE_PATHS, effective_models, resolve_provider_settings


def _vector_literal(values: list[float]) -> str:
    if not values or len(values) > 4096 or any(not math.isfinite(value) for value in values):
        raise ValueError("embedding dimension is invalid")
    return "[" + ",".join(format(float(value), ".9g") for value in values) + "]"


def _embedding_provider(model: str) -> str:
    prefix = model.split(":", 1)[0] if ":" in model else ""
    return prefix if is_direct(prefix) else "aiservice"


@asynccontextmanager
async def _embedding_requests() -> AsyncIterator[
    tuple[str, int, Callable[[list[str]], Awaitable[list[list[float]]]]]
]:
    async with session_scope(None, staff=True) as control_session:
        settings = await effective_models(control_session)
        provider = settings.get("embedding_provider", "aiservice")
        runtime = (
            await resolve_provider_settings(control_session, capability="embedding")
            if is_direct(provider)
            else None
        )
    if is_direct(provider):
        prefix = (
            "bifrost"
            if provider == BIFROST.provider
            else "openai"
            if provider == "openai_direct"
            else "deepseek"
            if provider == "deepseek_direct"
            else "ninerouter"
        )
        model = str(settings.get(f"{prefix}_embedding_model") or "").strip()
        assert runtime is not None
        client = direct_client(runtime)

        async def direct_embeddings(contents: list[str]) -> list[list[float]]:
            return [await client.embedding(model=model, content=content) for content in contents]

        try:
            yield f"{provider}:{model}", 1, direct_embeddings
        finally:
            await client.close()
        return

    base_url = settings["voicesanj_base_url"].rstrip("/")
    api_key = settings["api_key"].strip()
    model = settings["embedding_model"].strip()
    if not base_url or not api_key or not model:
        raise RuntimeError("embedding provider is not configured")
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=False) as http_client:

        async def local_embeddings(contents: list[str]) -> list[list[float]]:
            payload = {"model": model, "input": contents[0] if len(contents) == 1 else contents}
            headers = {"Authorization": f"Bearer {api_key}"}
            response = await http_client.post(
                f"{base_url}{AISERVICE_PATHS['embedding']}", headers=headers, json=payload
            )
            response.raise_for_status()
            body = response.json()
            vectors = _embedding_vectors(body, len(contents))
            # aiservice reports exact input tokens for embeddings; they count against the plan.
            await record_usage(
                body.get("usage") if isinstance(body, dict) else None,
                provider="aiservice",
                model=str(body.get("model") or model) if isinstance(body, dict) else model,
                origin="aiservice",
                feature="embedding",
                output_optional=True,
            )
            return vectors

        yield model, 16, local_embeddings


def _embedding_vectors(body: object, expected: int) -> list[list[float]]:
    rows = body.get("data") if isinstance(body, dict) else None
    if not isinstance(rows, list) or len(rows) != expected:
        raise ValueError("embedding provider returned an invalid vector count")
    vectors: dict[int, list[float]] = {}
    for row in rows:
        index = row.get("index", 0 if expected == 1 else None) if isinstance(row, dict) else None
        vector = row.get("embedding") if isinstance(row, dict) else None
        if (
            type(index) is not int
            or index in vectors
            or not 0 <= index < expected
            or not isinstance(vector, list)
        ):
            raise ValueError("embedding provider returned an invalid vector index")
        try:
            converted = [float(value) for value in vector]
        except (TypeError, ValueError) as exc:
            raise ValueError("embedding provider returned a nonnumeric vector") from exc
        if not converted or len(converted) > 4096 or not all(map(math.isfinite, converted)):
            raise ValueError("embedding provider returned an invalid vector")
        vectors[index] = converted
    if len({len(vector) for vector in vectors.values()}) > 1:
        raise ValueError("embedding provider returned inconsistent dimensions")
    return [vectors[index] for index in range(expected)]


async def embed(content: str) -> tuple[list[float], str]:
    async with _embedding_requests() as (model, _batch_size, request):
        return (await request([content]))[0], model


async def embed_index_chunks(
    chunks: list[str],
    cached: dict[tuple[str, str, str], str],
) -> tuple[list[tuple[list[float], str] | None], str]:
    """Embed unique missing chunks for one source and reuse its compatible vectors."""
    results: dict[str, tuple[list[float], str]] = {}
    last_error = ""
    try:
        async with _embedding_requests() as (model, batch_size, request):
            provider = _embedding_provider(model)
            missing: list[str] = []
            for content in dict.fromkeys(chunks):
                digest = hashlib.sha256(content.encode()).hexdigest()
                stored = cached.get((digest, model, provider))
                if stored is not None:
                    results[content] = (json.loads(stored), model)
                else:
                    missing.append(content)

            for offset in range(0, len(missing), batch_size):
                batch = missing[offset : offset + batch_size]
                try:
                    vectors = await request(batch)
                except Exception as exc:
                    last_error = type(exc).__name__
                    rejected_batch = isinstance(exc, ValueError) or (
                        isinstance(exc, httpx.HTTPStatusError)
                        and exc.response.status_code in {400, 422}
                    )
                    if len(batch) > 1 and rejected_batch:
                        for content in batch:
                            try:
                                results[content] = ((await request([content]))[0], model)
                            except Exception as single_error:
                                last_error = type(single_error).__name__
                    continue
                results.update(
                    (content, (vector, model))
                    for content, vector in zip(batch, vectors, strict=True)
                )
    except Exception as exc:
        last_error = type(exc).__name__
    return [results.get(chunk) for chunk in chunks], last_error


async def invalidate_embeddings() -> int:
    updated = 0
    for tenant_id in await operational_tenant_ids():
        async with session_scope(tenant_id) as session:
            for table in (
                "call_knowledge",
                "transcript_chunks",
                "operator_call_coachings",
                "org_knowledge_chunks",
            ):
                result = await session.execute(
                    text(
                        f"UPDATE {table} SET embedding = NULL, vector_status = 'pending', "
                        "next_retry_at = NULL, error_detail = NULL "
                        "WHERE embedding IS NOT NULL OR vector_status = 'ready'"
                    )
                )
                updated += int(getattr(result, "rowcount", 0) or 0)
    return updated


def _cypher_value(value: object) -> str:
    return json.dumps(str(value), ensure_ascii=False).replace("$", "\\u0024")


async def _index_graph(
    session: AsyncSession, call: Call, insight: CallInsight, operator_id: UUID | None
) -> None:
    call_id = _cypher_value(call.id)
    tenant_id = _cypher_value(call.tenant_id)
    operator = _cypher_value(operator_id) if operator_id else None
    statements = [
        f"MERGE (c:Call {{id: {call_id}}}) SET c.tenant_id = {tenant_id}",
    ]
    if operator is not None:
        statements.append(
            f"MERGE (o:Operator {{id: {operator}}}) "
            f"MERGE (c:Call {{id: {call_id}}}) MERGE (o)-[:HANDLED]->(c)"
        )
    for topic in sorted(set((insight.topics or []) + (insight.keywords or [])))[:20]:
        value = _cypher_value(topic)
        statements.append(
            f"MERGE (t:Topic {{name: {value}}}) "
            f"MERGE (c:Call {{id: {call_id}}}) MERGE (c)-[:HAS_TOPIC]->(t)"
        )
    if insight.sentiment:
        value = _cypher_value(insight.sentiment)
        statements.append(
            f"MERGE (s:Sentiment {{name: {value}}}) "
            f"MERGE (c:Call {{id: {call_id}}}) MERGE (c)-[:EXPRESSED]->(s)"
        )
    for statement in statements:
        await execute_cypher(session, f"{statement} RETURN 1", ("result",))


async def index_call(session: AsyncSession, tenant_id: UUID, call_id: UUID) -> None:
    call = await session.get(Call, call_id)
    if call is None or call.tenant_id != tenant_id:
        return
    insight = await session.get(CallInsight, call_id)
    if insight is None or not insight.summary:
        # A call without a summary has no call_knowledge row, but its transcript is still
        # searchable evidence, so it is chunked independently of the summary vector.
        await _index_transcript_chunks(session, call, tenant_id)
        return
    operator_id = (
        await session.execute(
            text(
                "SELECT operator_id FROM call_operator_assignments "
                "WHERE tenant_id = :tenant_id AND call_id = :call_id "
                "AND superseded_at IS NULL ORDER BY assigned_at DESC LIMIT 1"
            ),
            {"tenant_id": tenant_id, "call_id": call_id},
        )
    ).scalar_one_or_none()
    await session.execute(
        text(
            "INSERT INTO call_knowledge(call_id, tenant_id, operator_id, summary) "
            "VALUES (:call_id, :tenant_id, :operator_id, :summary) "
            "ON CONFLICT (call_id) DO UPDATE SET operator_id = EXCLUDED.operator_id, "
            "summary = EXCLUDED.summary, vector_status = 'pending', graph_status = 'pending', "
            "error_detail = NULL, updated_at = now()"
        ),
        {
            "call_id": call_id,
            "tenant_id": tenant_id,
            "operator_id": operator_id,
            "summary": insight.summary,
        },
    )
    vector_status = "failed"
    graph_status = "failed"
    errors: list[str] = []
    try:
        vector, model = await embed(insight.summary)
        embedding_provider = _embedding_provider(model)
        async with session.begin_nested():
            await session.execute(
                text(
                    "UPDATE call_knowledge SET embedding = CAST(:embedding AS vector), "
                    "embedding_model = :model, embedding_provider = :provider, "
                    "vector_status = 'ready', indexed_at = now(), "
                    "attempt_count = 0, last_attempt_at = now(), next_retry_at = NULL "
                    "WHERE call_id = :call_id AND tenant_id = :tenant_id"
                ),
                {
                    "embedding": _vector_literal(vector),
                    "model": model,
                    "provider": embedding_provider,
                    "call_id": call_id,
                    "tenant_id": tenant_id,
                },
            )
        vector_status = "ready"
    except Exception as exc:
        errors.append(f"vector: {exc}")
        await session.execute(
            text(
                "UPDATE call_knowledge SET attempt_count = attempt_count + 1, "
                "last_attempt_at = now(), next_retry_at = now() + "
                "(LEAST(3600, 30 * power(2, LEAST(attempt_count, 7))) * interval '1 second') "
                "WHERE call_id = :call_id AND tenant_id = :tenant_id"
            ),
            {"call_id": call_id, "tenant_id": tenant_id},
        )
    try:
        async with session.begin_nested():
            await _index_graph(session, call, insight, operator_id)
        graph_status = "ready"
    except Exception as exc:
        errors.append(f"graph: {exc}")
    await session.execute(
        text(
            "UPDATE call_knowledge SET vector_status = :vector_status, "
            "graph_status = :graph_status, error_detail = :error, updated_at = now() "
            "WHERE call_id = :call_id AND tenant_id = :tenant_id"
        ),
        {
            "vector_status": vector_status,
            "graph_status": graph_status,
            "error": "; ".join(errors)[:4000] or None,
            "call_id": call_id,
            "tenant_id": tenant_id,
        },
    )
    if vector_status == "ready":
        await _index_transcript_chunks(session, call, tenant_id)


def _without_graph_error(detail: str | None) -> str | None:
    if not detail:
        return None
    if detail.startswith("graph: "):
        return None
    return detail.partition("; graph: ")[0].strip() or None


async def retry_graph(session: AsyncSession, tenant_id: UUID, call_id: UUID) -> bool:
    call = await session.get(Call, call_id)
    insight = await session.get(CallInsight, call_id)
    if call is None or insight is None or call.tenant_id != tenant_id or not insight.summary:
        return False
    row = (
        await session.execute(
            text(
                "SELECT operator_id, error_detail FROM call_knowledge "
                "WHERE call_id = :call_id AND tenant_id = :tenant_id"
            ),
            {"call_id": call_id, "tenant_id": tenant_id},
        )
    ).one_or_none()
    if row is None:
        return False
    operator_id = row[0]
    error_detail = _without_graph_error(str(row[1]) if row[1] else None)
    try:
        async with session.begin_nested():
            await _index_graph(session, call, insight, operator_id)
        graph_status = "ready"
    except Exception as exc:
        graph_status = "failed"
        graph_error = f"graph: {exc}"
        error_detail = f"{error_detail}; {graph_error}" if error_detail else graph_error
    await session.execute(
        text(
            "UPDATE call_knowledge SET graph_status = :graph_status, "
            "error_detail = :error, updated_at = now() "
            "WHERE call_id = :call_id AND tenant_id = :tenant_id"
        ),
        {
            "graph_status": graph_status,
            "error": error_detail[:4000] if error_detail else None,
            "call_id": call_id,
            "tenant_id": tenant_id,
        },
    )
    return graph_status == "ready"


MAX_TRANSCRIPT_CHUNKS = 10000


def _chunks(content: str, size: int = 1200, overlap: int = 200) -> list[str]:
    text_value = " ".join(content.split())
    if not text_value:
        return []
    values: list[str] = []
    cursor = 0
    while cursor < len(text_value):
        values.append(text_value[cursor : cursor + size])
        if cursor + size >= len(text_value):
            break
        cursor += size - overlap
    return values[:MAX_TRANSCRIPT_CHUNKS]


async def _record_chunk_failure(
    session: AsyncSession, tenant_id: UUID, call_id: UUID, failed: int, total: int, detail: str
) -> None:
    """Back the call off so the backfill does not retry the same call on every tick."""
    await session.execute(
        text(
            "UPDATE call_knowledge SET attempt_count = attempt_count + 1, "
            "last_attempt_at = now(), next_retry_at = now() + "
            "(LEAST(3600, 30 * power(2, LEAST(attempt_count, 7))) * interval '1 second'), "
            "error_detail = :error, updated_at = now() "
            "WHERE call_id = :call_id AND tenant_id = :tenant_id"
        ),
        {
            "call_id": call_id,
            "tenant_id": tenant_id,
            "error": f"chunks: {failed}/{total} failed: {detail}"[:4000],
        },
    )


async def _transcript_chunks_complete(
    session: AsyncSession, call_id: UUID, tenant_id: UUID
) -> bool:
    """True when the call already has a non-empty chunk set whose every chunk is embedded."""
    value = (
        await session.execute(
            text(
                "SELECT bool_and(vector_status = 'ready' AND embedding IS NOT NULL) "
                "FROM transcript_chunks WHERE call_id = :call_id AND tenant_id = :tenant_id"
            ),
            {"call_id": call_id, "tenant_id": tenant_id},
        )
    ).scalar_one_or_none()
    return value is True


async def _index_transcript_chunks(session: AsyncSession, call: Call, tenant_id: UUID) -> None:
    transcript = await session.get(Transcript, call.id)
    if transcript is None:
        return
    content = transcript.corrected_text or transcript.full_text
    chunks = _chunks(content)
    if not chunks:
        return
    cached = await session.execute(
        text(
            "SELECT content_sha256, embedding_model, embedding_provider, embedding::text "
            "FROM transcript_chunks WHERE tenant_id = :tenant_id AND call_id = :call_id "
            "AND vector_status = 'ready' AND embedding IS NOT NULL"
        ),
        {"tenant_id": tenant_id, "call_id": call.id},
    )
    # Prepare the replacement before deleting old rows so partial provider failures are safe.
    embedded, last_error = await embed_index_chunks(
        chunks, {(digest, model, provider): vector for digest, model, provider, vector in cached}
    )
    failed = sum(item is None for item in embedded)
    if failed and await _transcript_chunks_complete(session, call.id, tenant_id):
        await _record_chunk_failure(session, tenant_id, call.id, failed, len(chunks), last_error)
        return
    await session.execute(
        text("DELETE FROM transcript_chunks WHERE call_id = :call_id AND tenant_id = :tenant_id"),
        {"call_id": call.id, "tenant_id": tenant_id},
    )
    failed = 0
    for ordinal, (chunk, result) in enumerate(zip(chunks, embedded, strict=True)):
        digest = hashlib.sha256(chunk.encode()).hexdigest()
        base = {
            "tenant_id": tenant_id,
            "call_id": call.id,
            "ordinal": ordinal,
            "content": chunk,
            "digest": digest,
            "revision_id": transcript.active_revision_id,
        }
        try:
            if result is None:
                raise RuntimeError(last_error or "embedding failed")
            vector, model = result
            # A savepoint keeps one bad row (for example a wrong dimension) from aborting
            # the surrounding analysis transaction.
            async with session.begin_nested():
                await session.execute(
                    text(
                        "INSERT INTO transcript_chunks "
                        "(tenant_id, call_id, ordinal, content, content_sha256, embedding, "
                        "source_revision_id, embedding_model, embedding_provider, "
                        "vector_status, last_attempt_at) "
                        "VALUES (:tenant_id, :call_id, :ordinal, :content, :digest, "
                        "CAST(:embedding AS vector), :revision_id, :model, :provider, "
                        "'ready', now())"
                    ),
                    {
                        **base,
                        "embedding": _vector_literal(vector),
                        "model": model,
                        "provider": _embedding_provider(model),
                    },
                )
        except Exception as exc:
            failed += 1
            last_error = str(exc)[:500]
            async with session.begin_nested():
                await session.execute(
                    text(
                        "INSERT INTO transcript_chunks "
                        "(tenant_id, call_id, ordinal, content, content_sha256, "
                        "source_revision_id, vector_status, attempt_count, last_attempt_at, "
                        "next_retry_at, error_detail) "
                        "VALUES (:tenant_id, :call_id, :ordinal, :content, :digest, "
                        ":revision_id, 'failed', 1, now(), now() + interval '30 seconds', "
                        ":error)"
                    ),
                    {**base, "error": last_error[:1000]},
                )
    if failed:
        await _record_chunk_failure(session, tenant_id, call.id, failed, len(chunks), last_error)


async def vector_call_ids(
    session: AsyncSession,
    tenant_id: UUID,
    question: str,
    limit: int,
    operator_id: UUID | None,
) -> list[UUID]:
    vector, model = await embed(question)
    operator_clause = "AND operator_id = :operator_id" if operator_id else ""
    rows = await session.execute(
        text(
            "SELECT call_id FROM call_knowledge WHERE tenant_id = :tenant_id "
            "AND vector_status = 'ready' AND embedding IS NOT NULL "
            "AND embedding_model = :model AND embedding_provider = :provider "
            f"{operator_clause} ORDER BY embedding <=> CAST(:embedding AS vector) LIMIT :limit"
        ),
        {
            "tenant_id": tenant_id,
            "operator_id": operator_id,
            "model": model,
            "provider": _embedding_provider(model),
            "embedding": _vector_literal(vector),
            "limit": limit,
        },
    )
    return [UUID(str(value)) for value in rows.scalars()]


async def vector_call_context(
    session: AsyncSession,
    tenant_id: UUID,
    question: str,
    limit: int,
    operator_id: UUID | None,
    call_id: UUID | None = None,
    *,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    query_embedding: tuple[list[float], str] | None = None,
) -> list[dict[str, object]]:
    vector, model = query_embedding if query_embedding is not None else await embed(question)
    operator_clause = (
        "AND EXISTS (SELECT 1 FROM call_operator_assignments a "
        "WHERE a.tenant_id = k.tenant_id AND a.call_id = k.call_id "
        "AND a.operator_id = :operator_id AND a.superseded_at IS NULL)"
        if operator_id
        else ""
    )
    call_clause = "AND k.call_id = :call_id" if call_id else ""
    window_clause = ""
    if from_date is not None:
        window_clause += " AND c.started_at >= :from_date"
    if to_date is not None:
        window_clause += " AND c.started_at < :to_date"
    rows = await session.execute(
        text(
            "SELECT k.call_id, c.started_at, k.summary "
            "FROM call_knowledge k "
            "JOIN calls c ON c.id = k.call_id AND c.tenant_id = k.tenant_id "
            "WHERE k.tenant_id = :tenant_id "
            "AND k.vector_status = 'ready' AND k.embedding IS NOT NULL "
            "AND k.embedding_model = :model AND k.embedding_provider = :provider "
            f"{operator_clause} {call_clause} {window_clause} "
            "ORDER BY k.embedding <=> CAST(:embedding AS vector) LIMIT :limit"
        ),
        {
            "from_date": from_date,
            "to_date": to_date,
            "tenant_id": tenant_id,
            "operator_id": operator_id,
            "call_id": call_id,
            "model": model,
            "provider": _embedding_provider(model),
            "embedding": _vector_literal(vector),
            "limit": limit,
        },
    )
    return [
        {
            "call_id": UUID(str(row.call_id)),
            "started_at": row.started_at,
            "summary": str(row.summary),
        }
        for row in rows
    ]


async def vector_transcript_context(
    session: AsyncSession,
    tenant_id: UUID,
    question: str,
    limit: int,
    operator_id: UUID | None,
    call_id: UUID | None = None,
    *,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    query_embedding: tuple[list[float], str] | None = None,
) -> list[dict[str, object]]:
    vector, model = query_embedding if query_embedding is not None else await embed(question)
    operator_join = ""
    operator_clause = ""
    if operator_id:
        operator_join = (
            "JOIN call_operator_assignments a ON a.call_id = c.id "
            "AND a.tenant_id = c.tenant_id AND a.superseded_at IS NULL "
        )
        operator_clause = "AND a.operator_id = :operator_id"
    call_clause = "AND t.call_id = :call_id" if call_id else ""
    window_clause = ""
    if from_date is not None:
        window_clause += " AND c.started_at >= :from_date"
    if to_date is not None:
        window_clause += " AND c.started_at < :to_date"
    rows = await session.execute(
        text(
            "SELECT t.call_id, c.started_at, t.ordinal, t.content, "
            "1 - (t.embedding <=> CAST(:embedding AS vector)) AS score "
            "FROM transcript_chunks t "
            "JOIN calls c ON c.id = t.call_id AND c.tenant_id = t.tenant_id "
            f"{operator_join}"
            "WHERE t.tenant_id = :tenant_id AND t.vector_status = 'ready' "
            "AND t.embedding IS NOT NULL AND t.embedding_model = :model "
            "AND t.embedding_provider = :provider "
            f"{operator_clause} {call_clause} {window_clause} "
            "ORDER BY t.embedding <=> CAST(:embedding AS vector) LIMIT :limit"
        ),
        {
            "from_date": from_date,
            "to_date": to_date,
            "tenant_id": tenant_id,
            "operator_id": operator_id,
            "call_id": call_id,
            "model": model,
            "provider": _embedding_provider(model),
            "embedding": _vector_literal(vector),
            "limit": limit,
        },
    )
    return [
        {
            "call_id": UUID(str(row.call_id)),
            "started_at": row.started_at,
            "ordinal": int(row.ordinal),
            "content": str(row.content),
            "score": float(row.score),
        }
        for row in rows
    ]


def expected_embedding(models: dict[str, str]) -> tuple[str, str]:
    """The (model id, provider) pair that new vectors are written with right now."""
    provider = models["embedding_provider"]
    if is_direct(provider):
        prefix = (
            "bifrost"
            if provider == BIFROST.provider
            else "openai"
            if provider == "openai_direct"
            else "deepseek"
            if provider == "deepseek_direct"
            else "ninerouter"
        )
        model = f"{provider}:{models[f'{prefix}_embedding_model'].strip()}"
    else:
        model = models["embedding_model"].strip()
    return model, _embedding_provider(model)


# Calls whose transcript still needs chunk vectors although they have no usable summary
# (the summary-driven backfill query never reaches them).
_TRANSCRIPT_ONLY_BACKFILL_SQL = (
    "SELECT tr.call_id FROM transcripts tr "
    "JOIN calls c ON c.id = tr.call_id "
    "LEFT JOIN call_insights i ON i.call_id = tr.call_id "
    "WHERE tr.tenant_id = :tenant_id AND i.summary IS NULL "
    "AND (NOT EXISTS (SELECT 1 FROM transcript_chunks t "
    "WHERE t.call_id = tr.call_id AND t.tenant_id = tr.tenant_id) "
    "OR EXISTS (SELECT 1 FROM transcript_chunks t "
    "WHERE t.call_id = tr.call_id AND t.tenant_id = tr.tenant_id "
    "AND (t.vector_status <> 'ready' "
    "OR t.embedding_model IS DISTINCT FROM :model "
    "OR t.embedding_provider IS DISTINCT FROM :provider "
    "OR t.source_revision_id IS DISTINCT FROM tr.active_revision_id))) "
    "AND NOT EXISTS (SELECT 1 FROM transcript_chunks t "
    "WHERE t.call_id = tr.call_id AND t.tenant_id = tr.tenant_id "
    "AND t.next_retry_at > now()) "
    "ORDER BY c.created_at DESC LIMIT 1"
)


async def backfill_next() -> str:
    async with session_scope(None, staff=True) as control_session:
        models = await effective_models(control_session)
    expected_model, expected_provider = expected_embedding(models)
    for tenant_id in await operational_tenant_ids():
        async with session_scope(tenant_id) as session:
            call_id = (
                await session.execute(
                    text(
                        "SELECT i.call_id FROM call_insights i "
                        "JOIN calls c ON c.id = i.call_id "
                        "LEFT JOIN call_knowledge k ON k.call_id = i.call_id "
                        "WHERE i.tenant_id = :tenant_id AND i.summary IS NOT NULL "
                        "AND (k.call_id IS NULL OR k.vector_status <> 'ready' "
                        "OR k.embedding_model IS DISTINCT FROM :model "
                        "OR k.embedding_provider IS DISTINCT FROM :provider "
                        "OR (EXISTS (SELECT 1 FROM transcripts tr WHERE tr.call_id = i.call_id) "
                        "AND (NOT EXISTS (SELECT 1 FROM transcript_chunks t "
                        "WHERE t.call_id = i.call_id AND t.tenant_id = i.tenant_id) "
                        "OR EXISTS (SELECT 1 FROM transcript_chunks t "
                        "JOIN transcripts tr ON tr.call_id = t.call_id "
                        "WHERE t.call_id = i.call_id AND t.tenant_id = i.tenant_id "
                        "AND (t.vector_status <> 'ready' "
                        "OR t.embedding_model IS DISTINCT FROM :model "
                        "OR t.embedding_provider IS DISTINCT FROM :provider "
                        "OR t.source_revision_id IS DISTINCT FROM tr.active_revision_id))))) "
                        "AND (k.next_retry_at IS NULL OR k.next_retry_at <= now()) "
                        "ORDER BY c.created_at DESC LIMIT 1"
                    ),
                    {
                        "tenant_id": tenant_id,
                        "model": expected_model,
                        "provider": expected_provider,
                    },
                )
            ).scalar_one_or_none()
            if call_id is None:
                call_id = (
                    await session.execute(
                        text(_TRANSCRIPT_ONLY_BACKFILL_SQL),
                        {
                            "tenant_id": tenant_id,
                            "model": expected_model,
                            "provider": expected_provider,
                        },
                    )
                ).scalar_one_or_none()
            if call_id is not None:
                await index_call(session, tenant_id, UUID(str(call_id)))
                return f"indexed:{tenant_id}:{call_id}"
    return "idle"


async def backfill_graph_next() -> str:
    for tenant_id in await operational_tenant_ids():
        async with session_scope(tenant_id) as session:
            call_id = (
                await session.execute(
                    text(
                        "SELECT call_id FROM call_knowledge "
                        "WHERE tenant_id = :tenant_id AND graph_status = 'failed' "
                        "AND updated_at <= now() - interval '30 seconds' "
                        "ORDER BY updated_at LIMIT 1"
                    ),
                    {"tenant_id": tenant_id},
                )
            ).scalar_one_or_none()
            if call_id is not None:
                ready = await retry_graph(session, tenant_id, UUID(str(call_id)))
                status = "indexed" if ready else "failed"
                return f"graph-{status}:{tenant_id}:{call_id}"
    return "idle"


async def graph_context(session: AsyncSession, call_ids: list[UUID]) -> str:
    if not call_ids:
        return ""
    # Apache AGE has no row-level security: keep only ids the tenant-scoped session can see.
    visible = (
        await session.execute(
            text("SELECT id FROM calls WHERE id = ANY(:ids)"), {"ids": list(call_ids)}
        )
    ).scalars()
    call_ids = [UUID(str(call_id)) for call_id in visible]
    if not call_ids:
        return ""
    values = ", ".join(_cypher_value(call_id) for call_id in call_ids)
    query = (
        "MATCH (c:Call)-[r]->(n) WHERE c.id IN ["
        + values
        + "] RETURN c.id, type(r), properties(n) LIMIT 100"
    )
    async with session.begin_nested():
        rows = await execute_cypher(session, query, ("call_id", "relation", "properties"))
    return "\n".join(
        f"تماس {call_id}: رابطه {relation} با {properties}"
        for call_id, relation, properties in rows
    )


# Tenant data that is never embedded today. Reported so the gap stays visible until each
# source type gets a builder. Names are fixed constants, never user input.
# Sources the assistant reads only through exact SQL tools. Everything else is indexed by
# `org_knowledge.SOURCES`; chat history is deliberately not shared across users.
UNINDEXED_SOURCES: tuple[tuple[str, str], ...] = (
    ("operator_scores", "operator_call_scores"),
    ("chat_messages", "chat_messages"),
)

_SUMMARY_COVERAGE_SQL = (
    "SELECT "
    "count(*) FILTER (WHERE i.summary IS NOT NULL) AS with_summary, "
    "count(*) FILTER (WHERE i.summary IS NULL) AS without_summary, "
    "count(*) FILTER (WHERE i.summary IS NOT NULL AND k.call_id IS NULL) AS missing, "
    "count(*) FILTER (WHERE k.vector_status = 'ready' AND k.embedding IS NOT NULL "
    "AND k.embedding_model = :model AND k.embedding_provider = :provider) AS ready, "
    "count(*) FILTER (WHERE k.vector_status = 'ready' AND k.embedding IS NOT NULL "
    "AND (k.embedding_model IS DISTINCT FROM :model "
    "OR k.embedding_provider IS DISTINCT FROM :provider)) AS wrong_model, "
    "count(*) FILTER (WHERE k.vector_status = 'failed') AS failed, "
    "count(*) FILTER (WHERE k.vector_status = 'pending') AS pending "
    "FROM call_insights i "
    "LEFT JOIN call_knowledge k ON k.call_id = i.call_id AND k.tenant_id = i.tenant_id "
    "WHERE i.tenant_id = :tenant_id"
)

_TRANSCRIPT_COVERAGE_SQL = (
    "WITH per_call AS ("
    "SELECT tr.call_id, "
    "count(ch.id) AS chunks, "
    "count(ch.id) FILTER (WHERE ch.vector_status = 'ready' AND ch.embedding IS NOT NULL "
    "AND ch.embedding_model = :model AND ch.embedding_provider = :provider) AS ok, "
    "count(ch.id) FILTER (WHERE ch.source_revision_id IS DISTINCT FROM "
    "tr.active_revision_id) AS stale "
    "FROM transcripts tr "
    "LEFT JOIN transcript_chunks ch ON ch.call_id = tr.call_id AND ch.tenant_id = tr.tenant_id "
    "WHERE tr.tenant_id = :tenant_id GROUP BY tr.call_id) "
    "SELECT count(*) AS total, "
    "count(*) FILTER (WHERE chunks = 0) AS no_chunks, "
    "count(*) FILTER (WHERE chunks > 0 AND ok = chunks AND stale = 0) AS complete, "
    "count(*) FILTER (WHERE chunks > 0 AND ok < chunks) AS partial, "
    "count(*) FILTER (WHERE chunks > 0 AND ok = chunks AND stale > 0) AS stale, "
    "count(*) FILTER (WHERE chunks >= :max_chunks) AS possibly_truncated, "
    "count(*) FILTER (WHERE chunks = 0 AND NOT EXISTS ("
    "SELECT 1 FROM call_insights ci WHERE ci.call_id = per_call.call_id "
    "AND ci.summary IS NOT NULL)) AS blocked_no_summary "
    "FROM per_call"
)


async def coverage_for_tenant(
    session: AsyncSession, tenant_id: UUID, model: str, provider: str
) -> dict[str, object]:
    """Read-only index coverage for one tenant, grouped by source type."""
    params = {"tenant_id": tenant_id, "model": model, "provider": provider}
    summary = (await session.execute(text(_SUMMARY_COVERAGE_SQL), params)).mappings().one()
    transcript = (
        (
            await session.execute(
                text(_TRANSCRIPT_COVERAGE_SQL),
                {**params, "max_chunks": MAX_TRANSCRIPT_CHUNKS},
            )
        )
        .mappings()
        .one()
    )
    calls_total = int(
        (
            await session.execute(
                text("SELECT count(*) FROM calls WHERE tenant_id = :tenant_id"),
                {"tenant_id": tenant_id},
            )
        ).scalar_one()
    )
    unindexed: dict[str, int] = {}
    for source_type, table in UNINDEXED_SOURCES:
        unindexed[source_type] = int(
            (
                await session.execute(
                    text(f"SELECT count(*) FROM {table} WHERE tenant_id = :tenant_id"),
                    {"tenant_id": tenant_id},
                )
            ).scalar_one()
        )
    return {
        "calls_total": calls_total,
        "call_summary": {key: int(value) for key, value in summary.items()},
        "transcript": {key: int(value) for key, value in transcript.items()},
        "unindexed_sources": unindexed,
    }


def merge_coverage(items: list[dict[str, object]]) -> dict[str, object]:
    """Sum per-tenant coverage dictionaries produced by `coverage_for_tenant`."""
    total: dict[str, object] = {
        "calls_total": 0,
        "call_summary": {},
        "transcript": {},
        "unindexed_sources": {},
    }
    for item in items:
        total["calls_total"] = int(total["calls_total"]) + int(item["calls_total"])  # type: ignore[call-overload]
        for section in ("call_summary", "transcript", "unindexed_sources"):
            target: dict[str, int] = total[section]  # type: ignore[assignment]
            for key, value in item[section].items():  # type: ignore[attr-defined]
                target[key] = target.get(key, 0) + int(value)
    return total
