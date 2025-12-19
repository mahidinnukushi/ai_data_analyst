from fastapi import FastAPI, UploadFile
import pandas as pd
import io, re, uuid
from openai import OpenAI

import os
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
app = FastAPI()

# In-memory store for uploaded DataFrames
dataframes = {}


@app.post("/upload_excel/")
async def upload_excel(file: UploadFile):
    """Upload Excel file and store in memory"""
    file_id = str(uuid.uuid4())
    contents = await file.read()

    # Load Excel into DataFrame
    df = pd.read_excel(io.BytesIO(contents))
    dataframes[file_id] = df

    return {
        "message": "✅ File uploaded successfully",
        "rows": len(df),
        "columns": list(df.columns),
        "file_id": file_id
    }


@app.post("/chat/")
async def chat_with_data(query: str, file_id: str):
    """Generate and run pandas code from user query"""
    if file_id not in dataframes:
        return {"error": "Invalid file_id. Please upload the file again."}

    df = dataframes[file_id]

    # 1️⃣ Ask GPT to generate pandas code
    prompt = f"""
    You are a Python data expert.
    You are given a pandas DataFrame named `df` with columns: {list(df.columns)}.
    Generate only **one line** of valid pandas code (no print, no markdown, no explanations)
    Do not Depend directly on data values, only on column names and DataFrame structure.
    Do not answer anything other than the code and give some custom message if the question is not related to the iven data.
    to answer the question:
    "{query}"
    Example:
    df['RA Type'].nunique()
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    raw_code = response.choices[0].message.content.strip()
    print("Raw GPT output:", raw_code)

    # 2️⃣ Clean up — extract only code
    match = re.search(r"```python(.*?)```", raw_code, re.DOTALL)
    if match:
        generated_code = match.group(1).strip()
    else:
        generated_code = raw_code.strip()

    # Remove extra words or explanations accidentally added
    generated_code = re.sub(r"^.*?df", "df", generated_code, flags=re.DOTALL)
    generated_code = generated_code.splitlines()[0].strip()

    print("Cleaned code:", generated_code)

    # 3️⃣ Evaluate safely
    try:
        safe_globals = {"__builtins__": {}}
        safe_locals = {"df": df, "pd": pd}

        result = eval(generated_code, safe_globals, safe_locals)

        if isinstance(result, pd.DataFrame):
            result_html = result.to_html(index=False)
            result_str = result.to_string()
        elif isinstance(result, pd.Series):
            result_html = result.to_frame().to_html()
            result_str = result.to_string()
        else:
            result_html = f"<p>{result}</p>"
            result_str = str(result)

    except Exception as e:
        result_str = f"⚠️ Error: {str(e)}"
        result_html = f"<p>{result_str}</p>"

    return {
        "query": query,
        "generated_code": generated_code,
        "result": result_str,
        "result_html": result_html
    }
