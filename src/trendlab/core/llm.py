# -*- coding: utf-8 -*-
"""ตัวสลับผู้ให้บริการ LLM (use_bedrock / use_nvidia / use_gemini / use_typhoon / use_deepseek ...) + safe_json_parse - ใช้ผ่านชื่อ tf (common.trend_final_subset)

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""
import os

from trendlab.core import env as _env  # noqa: F401  (.env ต้องโหลดก่อน import tf)
from trendlab.common import trend_final_subset as tf
from trendlab.core.manifest import record_model_used

class use_typhoon:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น Typhoon ชั่วคราว

    ทำไมต้องมี: OpenRouter credit หมด (2026-08-28) - Typhoon เป็น endpoint แบบ OpenAI-compatible
    เหมือนกัน (ดู TYPHOON_BASE_URL/TYPHOON_API_KEY/TYPHOON_MODEL ที่เตรียมช่องไว้ใน .env อยู่แล้ว
    แต่ไม่เคยถูกใช้จริง) - ฟังก์ชันใน trend_final.py เรียก client/MODEL_NAME/MODEL_NAME_META แบบ
    bare name จาก __globals__ ของโมดูลตัวเอง เหมือนกับ safe_json_parse ด้านบน - สลับตรงนี้ทีเดียว
    จึงพอสำหรับทุกฟังก์ชันที่ใช้ร่วมโดยไม่ต้องเขียนใหม่ และคืนค่าเดิมให้อัตโนมัติตอนออกจาก `with`

    ⚠️ ต้อง patch ทั้ง MODEL_NAME และ MODEL_NAME_META - เจอบั๊กจริงตอนรัน Phase 2 สาย Social
    (2026-08-28): patch แค่ MODEL_NAME_META ตัวเดียวตอนแรก แล้ว extract_strategic_keywords/
    summarize_trend_clusters ผ่านได้ปกติ (ใช้ MODEL_NAME_META) แต่ generate_trend_report_with_llm()
    ใช้ตัวแปรคนละตัว (`model=MODEL_NAME`) ยังชี้ไปที่โมเดล OpenRouter เดิมอยู่ พอยิงผ่าน Typhoon client
    เลยได้ "Error code: 400 - Model not found" ทันที (ค่าเดิม MODEL_NAME/MODEL_NAME_META ใน .env
    เท่ากันอยู่แล้วโดยบังเอิญ เลยไม่เคยเห็นความต่างของตัวแปรทั้งสองมาก่อน)

    วิธีใช้:
        with use_typhoon():
            df_keywords = tf.extract_strategic_keywords(df_trends)
    """

    def __enter__(self):
        import os
        from openai import OpenAI

        base_url = os.getenv("TYPHOON_BASE_URL")
        api_key = os.getenv("TYPHOON_API_KEY")
        model = os.getenv("TYPHOON_MODEL")
        if not (base_url and api_key and model):
            raise RuntimeError(
                "TYPHOON_BASE_URL / TYPHOON_API_KEY / TYPHOON_MODEL ยังไม่ครบใน .env - "
                "เติมให้ครบก่อนใช้ use_typhoon()"
            )
        self._orig_client = tf.client
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        tf.client = OpenAI(base_url=base_url, api_key=api_key)
        tf.MODEL_NAME = model
        tf.MODEL_NAME_META = model
        print(f"  🌀 สลับไปใช้ Typhoon ชั่วคราว (model={model}, base_url={base_url})")
        record_model_used(model)  # 🆕 (2026-09-12, audit C5) - manifest ต้องรู้ว่าขั้นนี้ใช้ fallback
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.client = self._orig_client
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        # 🆕 (2026-09-15) เดิม hardcode "สลับกลับเป็น OpenRouter แล้ว" เฉยๆ - ผิดตั้งแต่มี use_bedrock()
        # เพราะจุดที่เรียก use_typhoon() ซ้อนอยู่ใน use_bedrock() แล้วค่าที่คืนจริงคือ Bedrock ไม่ใช่
        # OpenRouter (ทำให้เจ้าของงานเข้าใจผิดว่ายังใช้ OpenRouter อยู่ตอนดู log จริง) - พิมพ์ชื่อโมเดลจริง
        # ที่กำลังคืนกลับไปแทน ตรงกับพฤติกรรมจริงเสมอไม่ว่าจะซ้อนอยู่ใน context ไหน
        print(f"  🌀 สลับกลับเป็นโมเดลเดิมแล้ว (model={self._orig_model_name})")
        return False


class use_nvidia:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น NVIDIA NIM ชั่วคราว

    ทำไมต้องมี: ทดสอบแล้ว (2026-08-28) ว่า Typhoon เอาตัวอย่างที่ฝังในพรอมต์ของ
    generate_trend_report_with_llm() (เช่น "CeraVe", "PDRN", "JK Beauty") ไปแต่งเป็นข้อค้นพบจริง
    ทั้งที่ไม่มีในข้อมูลเลย ต่างจาก GPT-5.6-Luna (โมเดลหลักผ่าน OpenRouter) ที่ปฏิเสธตัวอย่างพวกนี้ถูก
    ต้องเสมอ - ทดสอบ nvidia/nemotron-3-super-120b-a12b ด้วย prompt เดียวกันแล้วพบว่าปฏิเสธถูกต้อง
    เหมือน GPT-5.6-Luna จึงใช้เป็นตัวเลือกสำรองที่ปลอดภัยกว่า Typhoon สำหรับฟังก์ชันนี้โดยเฉพาะ

    NVIDIA_API ใช้กับ NIM catalog แบบ OpenAI-compatible ตรงๆ ที่ https://integrate.api.nvidia.com/v1
    (ต่างจาก ChatNVIDIA/langchain ที่ import ไว้ใน trend_final.py แต่ไม่เคยถูกใช้จริง - เป็นโค้ดตายจาก
    ตอนเปลี่ยนมาใช้ OpenRouter) เช็ค client.models.list() แล้วพบว่ารุ่นที่เคยรู้จัก (llama-3.1-70b-
    instruct ฯลฯ) ถูก NVIDIA เลิกให้บริการหมดแล้ว (410 Gone) ต้องดึงรายชื่อจริงมาดูก่อนเลือก

    🆕 (2026-09-10) รับ `model` param เลือกรุ่นได้ - default = super-120b (เดิม) / ใช้
    `NEMOTRON_ULTRA` (550b-a55b) สำหรับสาย News/Social เพราะ:
    - super-120b พัง summarize_trend_clusters (Longevity v2) JSON 5/5 - **ultra-550b ผ่าน**
    - deepseek-v4-pro (NVIDIA NIM) เจอ timeout roulette (127-300s+ แกว่ง, ~17% timeout แม้ prompt จิ๋ว)
      - ultra-550b เสถียร ~105-120s/call, รับ prompt ใหญ่ช็อตเดียว (ไม่ต้อง map-reduce)
    - anti-hallucination: ultra ดีกว่า super - เพิ่ม "Data Coverage Notice" ระบุสิ่งที่ไม่มีในข้อมูลเอง

    วิธีใช้: เหมือน use_typhoon() ทุกประการ
        with use_nvidia():                       # super-120b (default)
            df_keywords = tf.extract_strategic_keywords(df_trends)
        with use_nvidia(model=NEMOTRON_ULTRA):   # ultra-550b
            result = run_news_stream(topic=topic)
    """

    MODEL = "nvidia/nemotron-3-super-120b-a12b"
    BASE_URL = "https://integrate.api.nvidia.com/v1"

    def __init__(self, model=None, timeout=300):
        self.model = model or self.MODEL
        self.timeout = timeout

    def __enter__(self):
        import os
        from openai import OpenAI

        api_key = os.getenv("NVIDIA_API")
        if not api_key:
            raise RuntimeError("NVIDIA_API ยังไม่มีใน .env")
        self._orig_client = tf.client
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        tf.client = OpenAI(base_url=self.BASE_URL, api_key=api_key, timeout=self.timeout,
                           max_retries=1)
        tf.MODEL_NAME = self.model
        tf.MODEL_NAME_META = self.model
        print(f"  🟩 สลับไปใช้ NVIDIA NIM ชั่วคราว (model={self.model})")
        record_model_used(self.model)  # 🆕 (2026-09-12, audit C5)
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.client = self._orig_client
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        print("  🟩 สลับกลับเป็น OpenRouter แล้ว")
        return False


# nemotron ตัวใหญ่ - ใช้กับสาย News/Social (Longevity v2 JSON ผ่าน + เสถียรกว่า deepseek NVIDIA NIM)
NEMOTRON_ULTRA = "nvidia/nemotron-3-ultra-550b-a55b"


class use_gemini:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น Gemini (Google AI Studio) ชั่วคราว

    ทำไมต้องมี: `select_top_news()` (ข้อ 13/22 ใน Backlog) พังกับ NVIDIA nemotron เพราะโมเดลตอบ
    chain-of-thought ยาวปนอยู่ใน content เดียวกับ JSON แล้วโดน max_tokens ตัดก่อนถึง JSON จริง -
    เจ้าของงานยืนยันแล้วว่าไม่แก้โครงสร้าง select_top_news (ถูกต้องอยู่แล้ว ปัญหาคือพฤติกรรมโมเดล)
    จึงลองเปลี่ยนโมเดลแทน - ใช้ endpoint แบบ OpenAI-compatible ของ Google
    (https://generativelanguage.googleapis.com/v1beta/openai/) เสียบเข้า pattern เดียวกับ
    use_typhoon()/use_nvidia() ได้ตรงๆ

    GEMINI_KEY ต้องเป็น API key จริงจาก https://aistudio.google.com/apikey (ขึ้นต้น "AIzaSy...")
    ไม่ใช่ Project ID ที่ Google สร้างอัตโนมัติให้ (ขึ้นต้น "gen-lang-client-...") - เจอเคสใส่ผิดจริง
    ตอนตั้งค่าครั้งแรก (2026-08-31) ทดสอบยิง client.models.list() แล้วได้ 400 Please pass a valid
    API key จนกว่าจะเปลี่ยนเป็นคีย์จริง

    ⚠️ พบด้วยว่าโมเดลนี้เปิด "thinking" (reasoning) อัตโนมัติ กิน token ไปกับการคิดที่มองไม่เห็นก่อน
    แล้วค่อยตอบ JSON จริง - ทดสอบกับ pool 30 รายการจริงแล้วพบว่า max_tokens=500 ธรรมดาไม่พอ
    (thinking กิน ~480/500 token จนเหลือแค่ ~11 token ให้ JSON จริง ตอบมาไม่ครบ finish_reason="length")
    แก้ได้ด้วยการส่ง extra_body={"reasoning_effort": "none"} ตอนเรียก chat.completions.create -
    ทดสอบซ้ำแล้วได้ JSON ครบสะอาด finish_reason="stop" เลือกข่าวถูกต้อง 8/8 - **ต้องใส่พารามิเตอร์นี้
    เองตรงจุดที่เรียก ไม่ได้ผูกไว้ใน context manager นี้** เพราะเป็นพารามิเตอร์เฉพาะของ Gemini
    ไม่รับประกันว่า provider อื่น (Typhoon/NVIDIA/OpenRouter) จะไม่ error ถ้าได้รับ extra_body นี้ไปด้วย

    วิธีใช้: เหมือน use_typhoon()/use_nvidia() ทุกประการ (แต่ถ้าเรียกฟังก์ชันที่ต้องการ JSON แบบสั้น
    เช่น select_top_news ให้ส่ง extra_body={"reasoning_effort": "none"} เพิ่มเองตรงจุดเรียก)
        with use_gemini():
            df_keywords = tf.extract_strategic_keywords(df_trends)
    """

    # "gemini-flash-latest" ชี้ไปที่ gemini-3.7-flash (รุ่นล่าสุด) - free tier ของรุ่นล่าสุดจำกัดแค่
    # 20 request/วัน/โปรเจกต์/โมเดล (เจอจริง 2026-08-31 ตอนรัน News-Intl โดนโควตาหมดจากการทดสอบ)
    # ใช้ gemini-2.5-flash แทน (รุ่นก่อนหน้า โควตาแยกคนละก้อน ยังไม่โดนใช้ระหว่างทดสอบ)
    MODEL = "gemini-2.5-flash"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

    def __enter__(self):
        import os
        from openai import OpenAI

        api_key = os.getenv("GEMINI_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_KEY ยังไม่มีใน .env")
        self._orig_client = tf.client
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        tf.client = OpenAI(base_url=self.BASE_URL, api_key=api_key)
        tf.MODEL_NAME = self.MODEL
        tf.MODEL_NAME_META = self.MODEL
        print(f"  💎 สลับไปใช้ Gemini ชั่วคราว (model={self.MODEL})")
        record_model_used(self.MODEL)  # 🆕 (2026-09-12, audit C5)
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.client = self._orig_client
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        print("  💎 สลับกลับเป็น OpenRouter แล้ว")
        return False


def strip_gemma_thought(content):
    r"""ตัด <thought>...</thought> ที่ Gemma ฝังมาก่อนคำตอบจริงเสมอออก - **ต้องเรียกก่อน
    safe_json_parse ทุกครั้ง** เวลาใช้กับ Gemma (ดู use_gemma() ด้านล่างสำหรับเหตุผลเต็ม)

    ⚠️ บั๊กจริงที่พบและแก้ (2026-09-01): ถ้าไม่ตัด <thought> ออกก่อน `safe_json_parse`'s regex fallback
    (`re.search(r"(\{.*\}|\[.*\})", content, re.DOTALL)`) จะ greedy match จาก "{" ตัวแรกในความคิด (ที่
    Gemma มักร่าง JSON ตัวอย่าง/draft ไว้ข้างในระหว่างคิดด้วย) ไปจนถึง "}" ตัวสุดท้ายในคำตอบจริง ทำให้
    parse ผิดหรือได้ JSON ที่เป็นแค่ draft ไม่ใช่คำตอบสุดท้าย - ทดสอบยืนยันแล้วว่าเกิดขึ้นจริงกับ prompt
    ที่ให้โมเดลคิดหลายมุมก่อนสรุปคำตอบ (เช่น สร้างคำค้นหลายแบบ)
    """
    if not content:
        return content
    idx = content.find("</thought>")
    if idx != -1:
        return content[idx + len("</thought>"):].strip()
    return content


class use_gemma:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น Gemma 4 26B-A4B ชั่วคราว

    ทำไมต้องมี: เจ้าของงานอยากลดต้นทุนจุดที่ "ไม่ต้องวิเคราะห์" (แตกคำค้น, สกัด triplet, แตกคีย์เวิร์ด -
    งานเชิงกลไก ไม่ใช่งานสังเคราะห์อิสระที่เสี่ยงหลอนแบบ generate_trend_report) ด้วยโมเดลเล็กกว่า
    GPT-5.6-Luna - ทดสอบ Gemma 4 E2B ตามที่เสนอมาก่อน แต่ **ไม่มีให้ใช้ผ่าน Google AI Studio API เลย**
    (เช็คด้วย client.models.list() มีแค่ gemma-4-26b-a4b-it กับ gemma-4-31b-it - E2B น่าจะออกแบบมา
    สำหรับรันบนเครื่อง/edge device โดยเฉพาะ ไม่เปิดผ่าน cloud API ของ Google) เจ้าของงานเลือกใช้
    26B-A4B แทน (MoE จริงแค่ ~4B parameter ตอน inference คล้าย Typhoon's A3B) ผ่าน GEMINI_KEY เดิม
    ไม่ต้องหา key/provider ใหม่เลย

    ⚠️ พบด้วยว่า Gemma มี "thinking" ฝังในตัว **ปิดไม่ได้เลย** (ต่างจาก Gemini) - ทดสอบส่ง
    `extra_body={"reasoning_effort": "none"}` แบบเดียวกับที่ใช้กับ Gemini แล้วได้ error ตรงๆ:
    `400 - Thinking budget is not supported for this model` - ความคิดออกมาเป็นข้อความ
    `<thought>...</thought>` ฝังอยู่ใน content ตรงๆ (ไม่ใช่ hidden token แบบ Gemini) ตามด้วยคำตอบจริง
    ทดสอบแล้วว่าต้องให้ max_tokens กว้างพอ (300+ แม้กับคำตอบสั้นๆ) ไม่งั้นโดนตัดกลางความคิดก่อนถึง
    คำตอบจริงเหมือนปัญหาเดิมที่เจอกับ Gemini/NVIDIA (ดู use_gemini() ด้านบน)

    **ต้องเรียก `strip_gemma_thought(content)` ก่อน `safe_json_parse` เสมอ** - ไม่งั้นเสี่ยงได้ JSON
    ร่างจากข้างในความคิดแทนคำตอบจริง (ดู docstring ของ strip_gemma_thought ด้านบน)

    วิธีใช้: เหมือน use_typhoon()/use_gemini() แต่ต้อง strip thought ก่อน parse เสมอ
        with use_gemma():
            response = tf.client.chat.completions.create(
                model=tf.MODEL_NAME_META, messages=[...], max_tokens=600,
                response_format={"type": "json_object"},
            )
            data = safe_json_parse(strip_gemma_thought(response.choices[0].message.content))
    """

    MODEL = "gemma-4-26b-a4b-it"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

    def __enter__(self):
        import os
        from openai import OpenAI

        api_key = os.getenv("GEMINI_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_KEY ยังไม่มีใน .env")
        self._orig_client = tf.client
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        # timeout=120: เจอจริง (2026-09-01) ว่า client default timeout สั้นเกินสำหรับ Gemma บางครั้ง -
        # <thought> ที่ยาวไม่แน่นอนทำให้บาง request ใช้เวลานานกว่าปกติ ("Request timed out" 2 รอบติด
        # กับ batch ที่มี system prompt ยาว) ทดสอบแยกด้วย timeout=90 ผ่านใน 12.7s ปกติ - ให้ margin เผื่อ
        tf.client = OpenAI(base_url=self.BASE_URL, api_key=api_key, timeout=120)
        tf.MODEL_NAME = self.MODEL
        tf.MODEL_NAME_META = self.MODEL
        print(f"  🪶 สลับไปใช้ Gemma ชั่วคราว (model={self.MODEL})")
        record_model_used(self.MODEL)  # 🆕 (2026-09-12, audit C5)
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.client = self._orig_client
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        print("  🪶 สลับกลับเป็น OpenRouter แล้ว")
        return False


class use_deepseek:
    """Context manager สลับ tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น DeepSeek (ผ่าน OpenRouter เดิม) ชั่วคราว

    ทำไมต้องมี: เจ้าของงานอยากลดต้นทุนจุด "ไม่ต้องวิเคราะห์" ต่อ (ข้อ 4 ในแผน optimize) ด้วยโมเดลถูก
    กว่า Typhoon/Gemma อีก - เช็คราคาจริงจาก OpenRouter public models endpoint (ไม่ต้องมี credit ก็ดู
    ได้) พบว่า `deepseek/deepseek-v4-flash-0731` ถูกมาก: input $0.065/1M, output $0.18/1M (ถูกกว่า
    GPT-5.6-Luna ที่ $0.20/$1.20 ต่อ 1M ประมาณ 3-7 เท่า) แถม context window ใหญ่ถึง 1.31M token

    **เลือก `-0731` (รุ่นปักหมุดวันที่) แทน `deepseek-v4-flash-latest`** (มี `~` นำหน้าใน listing =
    alias ไม่ปักหมุดรุ่น) - บทเรียนจาก Gemini "gemini-flash-latest" ที่ชี้ไปรุ่นล่าสุดเสมอแล้วโควตา
    หมดเร็วกว่ารุ่นปักหมุด (ดู use_gemini() ด้านบน) แม้ OpenRouter จะคิดราคาต่างจาก free-tier quota
    ของ Google ก็ตาม แต่หลักการเดียวกัน (ปักหมุดรุ่น = คาดเดาพฤติกรรมได้แน่นอนกว่า)

    ⚠️ **ยังไม่เคยทดสอบจริง** (2026-09-01) - OpenRouter credit ยังไม่พอยิงตอนที่เขียนโค้ดนี้ (เจ้าของงาน
    ยืนยันว่ายังไม่เติม) เขียนไว้พร้อมใช้ทันทีที่มีเครดิต - ยังไม่รู้ว่ามีพฤติกรรม "thinking" ฝังแบบ
    Gemini/Gemma หรือไม่ (DeepSeek มีทั้งสาย R1 ที่คิดออกเสียงชัดเจน กับสาย V3/V4-flash ที่ไม่ใช่ reasoning
    model โดยดีไซน์ - เลือก v4-flash เพราะไม่ใช่สาย R1 แต่ยังไม่ได้ verify ด้วยการยิงจริง) **ต้องทดสอบ
    แบบเดียวกับ Typhoon/Gemini/Gemma ก่อนใช้งานจริงเสมอ** (ดูว่า JSON ออกสะอาดไหม, มี thought แฝงไหม)

    วิธีใช้: เหมือน use_typhoon() แต่ base_url เดิม (OpenRouter) ไม่ต้องเปลี่ยน client เลย แค่เปลี่ยน model
        with use_deepseek():
            df_keywords = tf.extract_strategic_keywords(df_trends)
    """

    MODEL = "deepseek/deepseek-v4-flash-0731"

    def __enter__(self):
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        # ไม่ต้องสร้าง client ใหม่ - DeepSeek อยู่บน OpenRouter เดิม (base_url/api_key เดียวกับ
        # tf.client ที่มีอยู่แล้ว) แค่เปลี่ยนชื่อโมเดลที่ยิงไปพอ
        tf.MODEL_NAME = self.MODEL
        tf.MODEL_NAME_META = self.MODEL
        print(f"  🐋 สลับไปใช้ DeepSeek ชั่วคราว (model={self.MODEL}, ผ่าน OpenRouter เดิม)")
        record_model_used(self.MODEL)  # 🆕 (2026-09-12, audit C5)
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        print("  🐋 สลับกลับเป็นโมเดลเดิมแล้ว")
        return False


class use_deepseek_nvidia:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น DeepSeek ผ่าน **NVIDIA
    NIM** ชั่วคราว - อย่าสับสนกับ use_deepseek() ด้านบน (คนละ deployment: นั่นคือ OpenRouter
    `deepseek/deepseek-v4-flash-0731` ยังไม่เคยทดสอบ ติดเครดิต OpenRouter ส่วนตัวนี้ผ่าน NVIDIA NIM
    ใช้ NVIDIA_API key เดิม ไม่ติดเครดิตอะไรเลย)

    ทำไมต้องมี: เจ้าของงานเสนอ `build.nvidia.com/deepseek-ai/deepseek-v4-pro-0813` (2026-09-09) - เช็ค
    จริงด้วย client.models.list() ผ่าน NVIDIA_API เดิม พบว่ามีจริง 3 ตัว: deepseek-v4-pro-0813,
    deepseek-v4-flash-0731, deepseek-coder-6.7b-instruct

    **⚠️ ห้ามใช้กับ generate_trend_report_with_llm() เด็ดขาด** - ทดสอบ anti-hallucination แบบเดียวกับ
    ที่ใช้คัดกรอง Typhoon/NVIDIA nemotron แล้ว (ป้อนข้อมูล scraped จริงที่ไม่มีคำว่า CeraVe/PDRN/JK
    Beauty/found & found/L'Oreal/La Roche-Posay เลย) **deepseek-v4-pro-0813 หลอนจริง** (แต่งคำเหล่านี้
    ใส่รายงานเอง 4 คำ) - ลองเพิ่มเกราะป้องกัน prompt แบบเข้มที่สุดแล้วก็ยังหลอน 3 คำ (ลดจาก 4) **ไม่ใช่
    ปัญหาที่แก้ด้วย prompt ได้ - เป็นข้อจำกัดความสามารถของโมเดล เหมือนที่สรุปไว้แล้วกับ NVIDIA nemotron/
    Typhoon (ข้อ 19)** ใช้ได้แค่กับงานที่ไม่ใช่การสังเคราะห์เรื่องเล่าจากตัวอย่างที่ฝังในพรอมต์ (เช่น
    extract_beauty_triplets, summarize_trend_clusters, extract_strategic_keywords, generate_th_queries)

    **ทดสอบ JSON compliance แล้ว** (deepseek-v4-pro-0813): ตอบ JSON สะอาด finish_reason=stop ไม่มี
    <thought> รั่วไหลใน content เหมือน Gemma/Gemini - ไม่ต้อง strip_gemma_thought() เลย

    ⚠️ **ช้ามาก** - ทดสอบแล้ว ~66-274 วินาที/call (prompt เล็กไปจนถึงใหญ่) คาดว่าเป็น reasoning ฝั่ง
    เซิร์ฟเวอร์ที่ไม่โชว์ใน content (คล้าย OpenAI o1-style) หรือคิว NVIDIA NIM community tier - ไม่เหมาะ
    กับงานที่ต้องยิงหลายครั้งติดกันเร็วๆ (เช่น select_top_news ที่มี retry loop) ใช้ได้ดีกับงานที่ยิง
    ไม่กี่ครั้ง/รอบ (ตั้งชื่อคลัสเตอร์ 5 ครั้ง, สกัด triplet 2-3 batch ฯลฯ) เท่านั้น

    วิธีใช้: เหมือน use_nvidia() ทุกประการ (base_url เดียวกัน คนละ model)
        with use_deepseek_nvidia():
            df_keywords = extract_strategic_keywords(df_trends)
    """

    MODEL = "deepseek-ai/deepseek-v4-pro-0813"
    BASE_URL = "https://integrate.api.nvidia.com/v1"

    def __enter__(self):
        import os
        from openai import OpenAI

        api_key = os.getenv("NVIDIA_API")
        if not api_key:
            raise RuntimeError("NVIDIA_API ยังไม่มีใน .env")
        self._orig_client = tf.client
        self._orig_model_name = tf.MODEL_NAME
        self._orig_model_meta = tf.MODEL_NAME_META
        # 🆕 (2026-09-10) max_retries=0 - เจอจริงว่า openai SDK default (max_retries=2) แอบ retry เอง
        # เงียบๆ เวลา timeout ทำให้ "fail" 1 ครั้งจริงๆ กินเวลา ~3x ของ timeout ที่ตั้งไว้ (300s เห็น
        # elapsed จริง ~900s ทั้ง pro และ flash) โดยไม่มี log ระหว่างทางเลย - ปิดตรงนี้แล้วให้
        # generate_trend_report_with_retry() ด้านล่างทำ retry เองแทน จะได้เห็น progress ทุกครั้ง
        tf.client = OpenAI(base_url=self.BASE_URL, api_key=api_key, timeout=300, max_retries=0)
        tf.MODEL_NAME = self.MODEL
        tf.MODEL_NAME_META = self.MODEL
        print(f"  🐋 สลับไปใช้ DeepSeek ผ่าน NVIDIA NIM ชั่วคราว (model={self.MODEL}, ช้า ~1-4 นาที/call)")
        record_model_used(self.MODEL)  # 🆕 (2026-09-12, audit C5)
        return tf.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        tf.client = self._orig_client
        tf.MODEL_NAME = self._orig_model_name
        tf.MODEL_NAME_META = self._orig_model_meta
        print("  🐋 สลับกลับเป็นโมเดลเดิมแล้ว")
        return False


class _BedrockMessage:
    """เลียนแบบ openai SDK's response.choices[0].message (มีแค่ .content ที่ทุกจุดเรียกใช้จริง)"""
    def __init__(self, content):
        self.content = content


class _BedrockChoice:
    """เลียนแบบ openai SDK's response.choices[0]"""
    def __init__(self, content, finish_reason):
        self.message = _BedrockMessage(content)
        self.finish_reason = finish_reason


class _BedrockUsage:
    """เลียนแบบ openai SDK's response.usage (ใช้กับ tf.total_input_tokens/total_output_tokens ที่มีอยู่แล้ว)"""
    def __init__(self, input_tokens, output_tokens):
        self.prompt_tokens = input_tokens
        self.completion_tokens = output_tokens


class _BedrockResponse:
    """เลียนแบบ openai SDK's ChatCompletion object ทั้งก้อน - ให้ resp.choices[0].message.content /
    resp.usage.prompt_tokens ใช้งานได้เหมือนเดิมทุกจุดที่มีอยู่แล้วในโปรเจกต์ (ทั้ง trend_final.py/
    trend_final_v2.py) โดยไม่ต้องแก้โค้ดผู้เรียกแม้แต่บรรทัดเดียว"""
    def __init__(self, converse_resp):
        # 🆕 content เป็น list ของ block (text/toolUse/...) - งานทั้งหมดในโปรเจกต์นี้เป็น text ล้วน
        # เอาเฉพาะ block ที่มี "text" มาต่อกัน (ปกติจะมีแค่ 1 block พอดี)
        blocks = converse_resp.get("output", {}).get("message", {}).get("content", [])
        text = "".join(b.get("text", "") for b in blocks)
        finish_reason_map = {  # แปลง Bedrock's stopReason -> ค่าที่โค้ดเดิมคุ้นเคย (OpenAI-style)
            "end_turn": "stop", "max_tokens": "length", "stop_sequence": "stop",
        }
        stop_reason = converse_resp.get("stopReason", "end_turn")
        self.choices = [_BedrockChoice(text, finish_reason_map.get(stop_reason, stop_reason))]
        usage = converse_resp.get("usage", {})
        self.usage = _BedrockUsage(usage.get("inputTokens", 0), usage.get("outputTokens", 0))


# โมเดลแบบ reasoning คิดก่อนตอบ และนับการคิดรวมใน maxTokens - งบเล็ก (เช่น 30) หมดตอนคิดจนไม่มีข้อความ
# ตอบเลย (gpt-oss-120b ทดสอบจริง 2026-09-15: stop=max_tokens, มีแต่ reasoningContent) จึงเพิ่มงบคิดให้
_REASONING_MODEL_PREFIXES = ("openai.gpt-oss",)
_REASONING_TOKEN_ALLOWANCE = 1024


def _is_usable_json(text):
    parsed = safe_json_parse(text or "")
    return isinstance(parsed, (dict, list)) and bool(parsed)


class _BedrockCompletions:
    """เลียนแบบ openai SDK's client.chat.completions (มีแค่ .create ที่ทุกจุดเรียกใช้จริง) - แปลง
    OpenAI-style messages=[{"role":..., "content":...}] -> Bedrock Converse API format แล้วแปลงผลกลับ

    🆕 (2026-09-15) เรียกซ้ำอัตโนมัติ (ครอบคลุมทุกจุดที่เรียกผ่าน shim นี้ ไม่ต้องแก้ผู้เรียก):
    - ผู้เรียกขอ JSON (ส่ง response_format มา) แต่ได้ข้อความที่ parse ไม่ได้ -> เรียกโมเดลเดิมซ้ำ 1 ครั้ง
      (อาการตอบมั่วที่เจอในรอบรันจริงเป็นแบบนานๆ ครั้ง) ถ้ายังไม่ได้ -> โมเดลสำรอง
    - เรียก API พัง (boto3 retry ในตัวไปแล้ว) หรือได้ข้อความว่าง -> ข้ามไปโมเดลสำรองเลย
    - ถ้าทุกทางไม่ได้: คืนผลสุดท้ายให้ผู้เรียกจัดการแบบเดิม หรือ raise error ตัวสุดท้าย"""
    def __init__(self, bedrock_client, model_id, fallback_model_id=None):
        self._client = bedrock_client
        self._model_id = model_id
        self._fallback_model_id = fallback_model_id if fallback_model_id != model_id else None

    def _converse(self, model_id, messages, temperature, max_tokens):
        system_blocks = [{"text": m["content"]} for m in (messages or []) if m.get("role") == "system"]
        conv_messages = [
            {"role": m["role"], "content": [{"text": m["content"]}]}
            for m in (messages or []) if m.get("role") != "system"
        ]
        kwargs = {"modelId": model_id, "messages": conv_messages}
        if system_blocks:
            kwargs["system"] = system_blocks
        is_reasoning = model_id.startswith(_REASONING_MODEL_PREFIXES)
        inference_config = {}
        if max_tokens is not None:
            inference_config["maxTokens"] = max_tokens + (_REASONING_TOKEN_ALLOWANCE if is_reasoning else 0)
        if temperature is not None:
            inference_config["temperature"] = temperature
        if inference_config:
            kwargs["inferenceConfig"] = inference_config
        if is_reasoning:
            kwargs["additionalModelRequestFields"] = {"reasoning_effort": "low"}
        return _BedrockResponse(self._client.converse(**kwargs))

    def create(self, model=None, messages=None, temperature=None, max_tokens=None,
               response_format=None, **_ignored):
        wants_json = response_format is not None
        plan = [self._model_id] + ([self._model_id] if wants_json else [])
        if self._fallback_model_id:
            plan.append(self._fallback_model_id)

        last_resp, last_error, reason, prev = None, None, "", None
        for model_id in plan:
            if prev is not None:
                if last_error is not None and model_id == self._model_id:
                    continue
                print(f"  🔁 {prev}: {reason} -> เรียกซ้ำด้วย {model_id}")
                if model_id != self._model_id:
                    record_model_used(model_id)
            prev = model_id
            try:
                resp = self._converse(model_id, messages, temperature, max_tokens)
            except Exception as e:
                last_error, reason = e, type(e).__name__
                continue
            last_error = None
            text = resp.choices[0].message.content
            if not text.strip():
                last_resp, reason = resp, "ได้ข้อความว่าง"
                continue
            if wants_json and not _is_usable_json(text):
                last_resp, reason = resp, "JSON ใช้ไม่ได้"
                continue
            return resp

        if last_resp is not None:
            return last_resp
        raise last_error


class _BedrockChat:
    def __init__(self, bedrock_client, model_id, fallback_model_id=None):
        self.completions = _BedrockCompletions(bedrock_client, model_id, fallback_model_id)


class _BedrockClientShim:
    """ตัวห่อทั้งก้อนให้หน้าตาเหมือน openai.OpenAI object - มีแค่ .chat.completions.create ที่ทุกจุดใน
    โปรเจกต์นี้เรียกใช้จริง (ไม่ครอบคลุม .embeddings/.models ฯลฯ เพราะไม่มีใครเรียกผ่าน tf.client แบบนั้น)"""
    def __init__(self, bedrock_client, model_id, fallback_model_id=None):
        self.chat = _BedrockChat(bedrock_client, model_id, fallback_model_id)


class use_bedrock:
    """Context manager สลับ tf.client/tf.MODEL_NAME/tf.MODEL_NAME_META ไปเป็น AWS Bedrock ชั่วคราว
    - เหมือน use_typhoon()/use_nvidia()/use_gemini() ทุกประการจากมุมมองผู้เรียก (with use_bedrock(): ...)
    แต่ Bedrock ใช้ boto3 + AWS credentials (bearer token หรือ SigV4) ไม่ใช่ OpenAI-compatible REST เหมือน
    5 ตัวข้างบนเลย (ดู Detail/05 งานที่ยังไม่ได้ทำ/แผนเปลี่ยนโมเดล LLM — Bedrock + Typhoon.md ข้อ "สิ่งที่
    ต้องทำก่อนเริ่มลงมือจริง" ข้อ 1) จึงต้องมี shim (_BedrockClientShim ด้านบน) แปลง boto3's converse()
    ให้หน้าตาเหมือน openai SDK's chat.completions.create() ทุกจุดที่มีอยู่แล้วในโปรเจกต์ (tf.client.chat.
    completions.create(...) ใน trend_final.py/trend_final_v2.py หลายสิบจุด) จะได้ไม่ต้องแก้โค้ดผู้เรียก
    เลยสักบรรทัด เหมือนตอนสลับ Typhoon/NVIDIA/Gemini - เป็นหลักการเดียวกันทั้งไฟล์

    **โมเดล:** หลัก `MODEL_ID` = GLM-5, สำรอง `FALLBACK_MODEL_ID` = Mistral Large 3 (เรียกซ้ำ/สลับสำรองอัตโนมัติ
    ใน `_BedrockCompletions.create()`) - ประวัติการเลือก (2026-09-15): Claude Sonnet 5 (account ไม่มีสิทธิ์
    Anthropic) → DeepSeek V3.2 (ตอบมั่วเป็นครั้งคราวในรอบรันจริง) → GLM-5 จากเทสเทียบจริง ดู Detail/05 งาน
    ที่ยังไม่ได้ทำ/แผนเปลี่ยนโมเดล LLM — Bedrock + Typhoon.md หัวข้อ "เลือกโมเดล GLM-5" - สลับเฉพาะจุดได้ผ่าน
    `use_bedrock(model_id=...)`

    รองรับ auth 2 แบบ (ตรวจ .env ตามลำดับนี้ - ใช้แบบแรกที่เจอค่า):
    1) **AWS_BEARER_TOKEN_BEDROCK** - Bedrock API key แบบ bearer token (ขึ้นต้นด้วย "ABSK" = long-term
       API key ที่ผูกกับ IAM user ตัวเดียว, หรือ short-term ก็ได้) ยืนยันจากเอกสาร AWS จริงแล้ว
       (2026-09-15, https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-use.html): แค่ set เป็น
       environment variable ชื่อนี้ตรงๆ แล้ว boto3.client("bedrock-runtime", region_name=...) จะใช้ได้เลย
       โดยไม่ต้องส่ง aws_access_key_id/aws_secret_access_key เลย (คนละกลไกกับ SigV4 key pair ด้านล่าง)
    2) **AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY** - SigV4 key pair แบบดั้งเดิม (IAM user access key
       ปกติ ขึ้นต้นด้วย AKIA/ASIA ไม่ใช่ ABSK) เผื่อในอนาคตเปลี่ยนไปใช้แบบนี้แทน

    ต้องมีค่าจริงอย่างใดอย่างหนึ่งใน .env ก่อนใช้ (ยังไม่มีค่าจริงจนกว่าเจ้าของงานจะเอาคีย์มาวาง - เตรียม
    โค้ดไว้ให้พร้อมใช้ทันทีที่มีคีย์ ไม่ต้องแก้โค้ดอะไรเพิ่มแล้ว)

    วิธีใช้: เหมือน use_typhoon()/use_nvidia() ทุกประการ
        with use_bedrock():
            df_keywords = tf.extract_strategic_keywords(df_trends)
    """

    # 🆕 (2026-09-15) GLM-5 หลัก / Mistral Large 3 สำรอง (เดิม gpt-oss-120b) - เลือกจากเทสเทียบจริง ดูหัวข้อ
    # "เลือกโมเดล GLM-5" ใน Detail/05 งานที่ยังไม่ได้ทำ/แผนเปลี่ยนโมเดล LLM — Bedrock + Typhoon.md
    MODEL_ID = "zai.glm-5"
    FALLBACK_MODEL_ID = "mistral.mistral-large-3-675b-instruct"

    def __init__(self, model_id=None, region=None, module=None):
        self.model_id = model_id or self.MODEL_ID
        self.region = region or os.getenv("AWS_REGION") or "us-east-1"
        # 🆕 (2026-09-16) module: โมดูลที่จะแพตช์ (default = trend_final v1 ที่ tf ชี้ไป) - trend_final_v2 มี
        # client/MODEL_NAME ของตัวเองแยกกัน ต้องส่ง module=tf2 เช่น `with use_bedrock(module=tf2):` รอบ
        # forecast_trend() (Step 6-7 ข้างในเคยยิง OpenRouter ที่เครดิตหมด -> 402 ทุกรอบ)
        self.module = module or tf

    def __enter__(self):
        import boto3

        bearer_token = os.getenv("AWS_BEARER_TOKEN_BEDROCK")
        access_key = os.getenv("AWS_ACCESS_KEY_ID")
        secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

        if bearer_token:
            # 🆕 Bedrock API key (ABSK) - ต้อง set เป็น env var ชื่อนี้ตรงๆ ให้ boto3 มองเห็นเอง
            # (ไม่ใช่ parameter ที่ส่งเข้า boto3.client() ตรงๆ เหมือน access_key/secret_key)
            os.environ["AWS_BEARER_TOKEN_BEDROCK"] = bearer_token
            bedrock_client = boto3.client("bedrock-runtime", region_name=self.region)
        elif access_key and secret_key:
            bedrock_client = boto3.client(
                "bedrock-runtime", region_name=self.region,
                aws_access_key_id=access_key, aws_secret_access_key=secret_key,
            )
        else:
            raise RuntimeError(
                "ยังไม่มีคีย์ AWS Bedrock ใน .env - เติม AWS_BEARER_TOKEN_BEDROCK (คีย์ที่ขึ้นต้นด้วย "
                "ABSK) หรือ AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY ก่อนใช้ use_bedrock() "
                "(ดู Detail/05 งานที่ยังไม่ได้ทำ/แผนเปลี่ยนโมเดล LLM — Bedrock + Typhoon.md)"
            )
        m = self.module
        self._orig_client = m.client
        self._orig_model_name = m.MODEL_NAME
        self._orig_model_meta = m.MODEL_NAME_META
        m.client = _BedrockClientShim(bedrock_client, self.model_id, self.FALLBACK_MODEL_ID)
        m.MODEL_NAME = self.model_id
        m.MODEL_NAME_META = self.model_id
        record_model_used(self.model_id)
        print(f"  🟧 สลับไปใช้ AWS Bedrock ชั่วคราว (model={self.model_id}, region={self.region}, "
              f"module={m.__name__})")
        return m.client

    def __exit__(self, exc_type, exc_val, exc_tb):
        m = self.module
        m.client = self._orig_client
        m.MODEL_NAME = self._orig_model_name
        m.MODEL_NAME_META = self._orig_model_meta
        print("  🟧 สลับกลับเป็นโมเดลเดิมแล้ว")
        return False


# ต้องเก็บของเดิมไว้ก่อน monkey-patch ด้านล่าง ไม่งั้น fallback ใน safe_json_parse() จะเรียกตัวเองไม่รู้จบ
# (เจอจริง 2026-08-28 ตอนรัน News-Intl: "maximum recursion depth exceeded" ทุกครั้งที่ json.loads()
# ตรงๆ พัง เพราะ tf.safe_json_parse ถูก patch เป็นฟังก์ชันนี้เองไปแล้ว เรียก tf.safe_json_parse(content)
# ในบรรทัด fallback จึงกลายเป็นเรียกตัวเองซ้ำไม่มีที่สิ้นสุด - ไม่เคยโผล่มาก่อนเพราะ json.loads() ตรงๆ
# ผ่านทุกครั้งในการรันก่อนหน้านี้ พอเจอ response ที่ parse ตรงๆ ไม่ผ่านครั้งแรกถึงเจอบั๊กนี้)
_original_tf_safe_json_parse = tf.safe_json_parse


def safe_json_parse(content):
    """เวอร์ชันที่แก้บั๊กแล้ว - ลอง json.loads() ตรงๆ ก่อนเสมอ

    ต้นตอ: tf.safe_json_parse ทำ content.replace('\\\\"', '"') แบบไม่มีเงื่อนไข (ตั้งใจแก้ปัญหา
    โมเดลเล็กที่ over-escape) แต่ไปทำลาย escaped quote ที่ถูกต้องตามหลัก JSON ด้วย เช่นเวลา LLM
    ตอบว่า "...a \\"Moisture Barrier\\"..." จะพังทันที - เจอจริงตอนรัน pilot อีคอมเมิร์ซต่างประเทศ
    (2026-08-27) ดู Backlog ข้อ 11

    🆕 (2026-09-01) เรียก strip_gemma_thought() ก่อนเสมอ - ไม่มีผลกับ provider อื่นที่ไม่มี <thought>
    เลย (คืนค่าเดิมตรงๆ) แต่ป้องกัน Gemma ไม่ให้ parse ผิดไปจับ JSON ร่างที่อยู่ในความคิดแทนคำตอบจริง
    (ดู use_gemma() + strip_gemma_thought() ด้านบนสำหรับเหตุผลเต็ม)
    """
    import json
    if not content or not isinstance(content, str):
        return None
    content = strip_gemma_thought(content).strip()
    try:
        return json.loads(content)
    except Exception:
        pass
    return _original_tf_safe_json_parse(content)  # fallback ของเดิม (ต้องเป็นตัวที่เก็บไว้ก่อน patch)


# Monkey-patch: ฟังก์ชันอื่นๆ ใน trend_final.py (extract_strategic_keywords, summarize_trend_clusters,
# categorize_to_pillars, extract_beauty_triplets ฯลฯ) เรียก safe_json_parse() แบบ bare name ภายใน
# ไฟล์ตัวเอง - ชื่อนี้ resolve จาก __globals__ ของโมดูล trend_final ตอนรันจริง ไม่ใช่จาก namespace
# ของสคริปต์ที่เรียกมันมา ดังนั้นแค่เรียกผ่าน tf.extract_strategic_keywords(...) เฉยๆ จะยังโดนบั๊ก
# เดิมอยู่ (ดู safe_json_parse ด้านบน) - patch ตรงนี้ทีเดียวทำให้ทุกฟังก์ชันในโมดูลได้ใช้เวอร์ชันที่
# แก้แล้วโดยอัตโนมัติ ปลอดภัยเพราะแค่ลอง json.loads() ก่อนเสมอ ไม่เปลี่ยนพฤติกรรมกรณีอื่นเลย
tf.safe_json_parse = safe_json_parse
