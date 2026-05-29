import time
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Inches

def capture_screenshots():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Check backend readiness
        print("Waiting for API to be ready...")
        page.goto("http://localhost:8000/docs", wait_until="networkidle")
        try:
            page.wait_for_selector('.swagger-ui', timeout=15000)
            time.sleep(2)
            page.screenshot(path="api_screenshot.png")
            print("API Screenshot Captured!")
        except Exception as e:
            print(f"Failed to capture API screenshot: {e}")
        
        # Check frontend readiness
        print("Waiting for UI to be ready...")
        page.goto("http://localhost:8501", wait_until="networkidle")
        try:
            page.wait_for_selector('h1', timeout=20000) # Streamlit h1 for title
            time.sleep(3)
            page.screenshot(path="ui_screenshot.png")
            print("UI Screenshot Captured!")
        except Exception as e:
            print(f"Failed to capture UI screenshot: {e}")
        
        browser.close()

def create_ppt():
    prs = Presentation()
    
    # Title Slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    title.text = "Financial RAG Analyst (FinSight AI)"
    subtitle.text = "Production-style LLM + RAG chatbot for document-grounded financial research"
    
    # Architecture Slide
    bullet_slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(bullet_slide_layout)
    shapes = slide.shapes
    title_shape = shapes.title
    body_shape = shapes.placeholders[1]
    title_shape.text = "Key Features & Architecture"
    tf = body_shape.text_frame
    tf.text = "Answers filing/transcript questions with citations."
    p = tf.add_paragraph()
    p.text = "Temporal retrieval for quarter-over-quarter and year-over-year."
    p = tf.add_paragraph()
    p.text = "Converts markdown tables into searchable semantic statements."
    p = tf.add_paragraph()
    p.text = "Tracks risk-term frequency over time by company."
    p = tf.add_paragraph()
    p.text = "Enforces guardrails: no buy/sell advice, no price prediction."
    
    # UI Screenshot Slide
    try:
        blank_slide_layout = prs.slide_layouts[5]
        slide = prs.slides.add_slide(blank_slide_layout)
        slide.shapes.title.text = "FinSight AI - Application Interface"
        img_path = "ui_screenshot.png"
        # Display image with appropriate size
        slide.shapes.add_picture(img_path, Inches(1), Inches(2), width=Inches(8))
    except Exception as e:
        print(f"Skipping UI slide due to missing screenshot: {str(e)}")
        
    # API Screenshot Slide
    try:
        blank_slide_layout = prs.slide_layouts[5]
        slide = prs.slides.add_slide(blank_slide_layout)
        slide.shapes.title.text = "Backend API - Swagger Documentation"
        img_path = "api_screenshot.png"
        slide.shapes.add_picture(img_path, Inches(1), Inches(2), width=Inches(8))
    except Exception as e:
        print(f"Skipping API slide due to missing screenshot: {str(e)}")
        
    prs.save("FinSight_AI_Presentation.pptx")
    print("Presentation saved as FinSight_AI_Presentation.pptx")

if __name__ == "__main__":
    # Give the background processes a few more seconds to fully boot
    time.sleep(5)
    capture_screenshots()
    create_ppt()
