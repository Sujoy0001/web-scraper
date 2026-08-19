import io
import json
import pandas as pd
from typing import List
from fastapi.responses import StreamingResponse, Response
from app.models import ScrapedItem


def generate_csv_response(items: List[ScrapedItem], filename: str = "scraped_data.csv") -> StreamingResponse:
    """Generate downloadable CSV StreamingResponse from list of ScrapedItem objects."""
    data = []
    for item in items:
        data.append({
            "ID": item.id,
            "Job ID": item.job_id,
            "Title / Headline": item.title,
            "Price / Meta": item.price_or_value,
            "Target URL": item.url,
            "Content Snippet": item.content,
            "Created At": item.created_at.strftime("%Y-%m-%d %H:%M:%S") if item.created_at else "",
        })

    df = pd.DataFrame(data if data else [{
        "ID": "", "Job ID": "", "Title / Headline": "", "Price / Meta": "", "Target URL": "", "Content Snippet": "", "Created At": ""
    }])

    stream = io.StringIO()
    df.to_csv(stream, index=False)
    stream.seek(0)

    response = StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv"
    )
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def generate_json_response(items: List[ScrapedItem], filename: str = "scraped_data.json") -> Response:
    """Generate downloadable JSON file Response from list of ScrapedItem objects."""
    data = [item.to_dict() for item in items]
    json_str = json.dumps(data, indent=2)

    response = Response(
        content=json_str,
        media_type="application/json"
    )
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
