# EchoLink Workflow API Contracts

## Authentication

All workflow endpoints require the Java login token:

```http
Authorization: Bearer <token>
```

The Slicer desktop callback additionally uses `X-EchoLink-Desktop-Key`.

## Image identity

The UI sends `dataset_id`, `case_id`, and `image_id`. It must not send an absolute Windows path.

## Job response

```json
{
  "code": 200,
  "data": {
    "id": "uuid",
    "dataset_id": "...",
    "kind": "extraction",
    "method": "basic",
    "status": "queued",
    "progress": 0,
    "artifacts": [],
    "error": "",
    "source_job": null
  }
}
```

Supported `kind`: `extraction`, `analysis`, `report`, `export`.

Supported states: `queued`, `running`, `waiting_roi`, `saving`, `syncing`, `completed`, `failed`, `cancelled`.

## Job control

```text
POST /workflow/datasets/{datasetId}/jobs/{jobId}/cancel
GET  /workflow/datasets/{datasetId}/jobs/{jobId}/retry
```

Cancellation is idempotent. Retry returns a new-submission instruction and does not overwrite the old artifacts.
