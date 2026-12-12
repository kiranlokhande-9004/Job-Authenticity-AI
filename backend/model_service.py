import os
import json
import re
import httpx

from fastapi import HTTPException


API_URL = "https://api.prod.adaptionlabs.ai/api/v1/responses"
MODEL_ID = "qwen3.8-27b"


async def classify_job(job_title, company_name, job_description):

    api_key = os.getenv("ADAPTION_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Adaption API key is not configured."
        )

    instructions = """
    You are a job posting authenticity classification assistant.

    Classify job postings into exactly two categories:
    REAL or FAKE.

    Evaluate the complete job description.

    Consider:
    - Recruitment practices
    - Company information
    - Job responsibilities
    - Compensation claims
    - Application procedures
    - Suspicious payment requests
    - Misleading recruitment language

    Important:
    - Do not automatically classify remote jobs as fake.
    - Do not automatically classify high salaries as fake.
    - Missing information alone is not proof of fraud.
    - Do not invent evidence.
    - Clearly acknowledge insufficient evidence.

    Return only valid JSON:

    {
      "prediction": "REAL or FAKE",
      "explanation": "Brief evidence-based explanation",
      "indicators": ["Observed indicator 1"]
    }

    Do not generate confidence percentages.
    """

    user_input = f"""
    Job Title: {job_title}

    Company: {company_name}

    Job Description:
    {job_description}
    """

    payload = {
        "model": MODEL_ID,
        "instructions": instructions,
        "input": user_input,
        "temperature": 0,
        "max_output_tokens": 1500,
        "store": False
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                API_URL,
                headers=headers,
                json=payload
            )

        if response.status_code != 200:
            print("ADAPTION API ERROR")
            print("Status Code:", response.status_code)
            print("Response:", response.text[:2000])

            raise HTTPException(
                status_code=502,
                detail=f"Adaption API returned status {response.status_code}."
            )

        result = response.json()

        print("ADAPTION TOP-LEVEL KEYS:", list(result.keys()) if isinstance(result, dict) else type(result).__name__)

        if isinstance(result, dict):
            print("OUTPUT_TEXT:", repr(result.get("output_text")))
            print("OUTPUT:", repr(result.get("output"))[:3000])

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="AI model request timed out."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to Adaption AI service."
        )


    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="AI model request timed out."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to Adaption AI service."
        )

    text = result.get("output_text", "")

    if not text:
        parts = []

        for item in result.get("output", []):
            if item.get("type") == "message":
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        parts.append(content.get("text", ""))

        text = "\n".join(parts)

    if not text:
        raise HTTPException(
            status_code=502,
            detail="AI model returned an empty response."
        )

    text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        text.strip()
    )

    try:
        prediction_data = json.loads(text)

    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)

        if not match:
            raise HTTPException(
                status_code=502,
                detail="AI returned invalid JSON."
            )

        try:
            prediction_data = json.loads(match.group(0))

        except json.JSONDecodeError:
            raise HTTPException(
                status_code=502,
                detail="AI returned incomplete JSON."
            )

    prediction = str(
        prediction_data.get("prediction", "")
    ).upper().strip()

    if prediction not in ["REAL", "FAKE"]:
        raise HTTPException(
            status_code=502,
            detail="AI returned an invalid classification."
        )

    explanation = prediction_data.get("explanation", "")
    indicators = prediction_data.get("indicators", [])

    if not isinstance(explanation, str):
        explanation = ""

    if not isinstance(indicators, list):
        indicators = []

    return {
        "prediction": prediction,
        "score_percent": None,
        "explanation": explanation,
        "indicators": [
            str(item) for item in indicators
        ]
    }

