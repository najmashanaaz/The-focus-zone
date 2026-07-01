import os
import json
from flask import Flask, render_template, request, jsonify, send_file, make_response
from werkzeug.utils import secure_filename
from database.db import (
    init_db, get_folders, create_folder, delete_folder,
    create_note, update_note, get_notes, get_note_by_id, delete_note,
    save_quiz_result, get_quiz_results, get_settings, save_setting, get_setting,
    get_chat_sessions, create_chat_session, delete_chat_session,
    get_chat_messages, add_chat_message, clear_session_messages
)

# Core imports
from utils.pdf_reader import extract_text_from_file
from utils.ocr import extract_text_from_image
from utils.summary import (
    generate_custom_summary, generate_key_points, generate_definitions,
    generate_formulas, generate_dates_and_events, generate_revision_notes, explain_like_10
)
from utils.quiz import generate_flashcards, generate_mcq, analyze_performance
from utils.chatbot import get_tutor_response, generate_topic_practice

# PDF export imports
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'the-focus-zone-dev-key-change-me')
app.config['MAX_CONTENT_LENGTH'] = 24 * 1024 * 1024  # Max 24MB uploads

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'images', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize DB on load
init_db()

# --- WEB PAGE ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/upload')
def upload_page():
    return render_template('upload.html')

@app.route('/summary')
@app.route('/summary/<int:note_id>')
def summary_page(note_id=None):
    return render_template('summary.html', note_id=note_id)

@app.route('/quiz')
@app.route('/quiz/<int:note_id>')
def quiz_page(note_id=None):
    return render_template('quiz.html', note_id=note_id)

@app.route('/chat')
def chat_page():
    return render_template('chat.html')

@app.route('/saved')
def saved_page():
    return render_template('saved.html')

@app.route('/settings')
def settings_page():
    return render_template('settings.html')


# --- API ROUTES ---

# 1. Folders CRUD
@app.route('/api/folders', methods=['GET', 'POST'])
def api_folders():
    if request.method == 'POST':
        data = request.json or {}
        name = data.get('name', '').strip()
        if not name:
            return jsonify({'error': 'Folder name is required'}), 400
        
        folder_id = create_folder(name)
        if folder_id is None:
            return jsonify({'error': 'Folder already exists'}), 400
        return jsonify({'id': folder_id, 'name': name})
    
    # GET method
    return jsonify(get_folders())

@app.route('/api/folders/<int:folder_id>', methods=['DELETE'])
def api_delete_folder(folder_id):
    delete_folder(folder_id)
    return jsonify({'success': True})

# 2. File Upload and Extraction
@app.route('/api/upload', methods=['POST'])
def api_upload():
    # Can upload a file, OR send text directly
    if 'file' not in request.files:
        typed_text = request.form.get('text', '').strip()
        if not typed_text:
            return jsonify({'error': 'No file or text provided'}), 400
        return jsonify({
            'filename': 'typed_notes.txt',
            'extracted_text': typed_text
        })
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    filename = secure_filename(file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    
    # Check format and extract text
    ext = os.path.splitext(filename)[1].lower()
    try:
        if ext in ['.png', '.jpg', '.jpeg', '.webp']:
            extracted_text = extract_text_from_image(file_path)
        else:
            extracted_text = extract_text_from_file(file_path)
            
        # Optional: delete file after extraction to save space, but let's keep it in upload folder for now
        # os.remove(file_path)
        
        return jsonify({
            'filename': filename,
            'extracted_text': extracted_text
        })
    except Exception as e:
        # If processing fails, return details
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': str(e)}), 500

# 3. Document Processing (Summaries, Definitions, Explained like 10)
@app.route('/api/summarize', methods=['POST'])
def api_summarize():
    data = request.json or {}
    text = data.get('text', '').strip()
    title = data.get('title', 'My Study Notes').strip()
    folder_id = data.get('folder_id')
    length = data.get('length', 'medium')
    
    if not text:
        return jsonify({'error': 'Text content is required'}), 400
        
    try:
        # Generate summary
        summary_text = generate_custom_summary(text, length)
        
        # Save note initially in database
        # We can dynamically decide to save on request, or auto-save and let the user manage
        note_id = create_note(
            title=title,
            raw_text=text,
            folder_id=folder_id if folder_id != -1 else None,
            summary_medium=summary_text if length == 'medium' else None,
            summary_short=summary_text if length == 'short' else None,
            summary_detailed=summary_text if length == 'detailed' else None
        )
        
        return jsonify({
            'note_id': note_id,
            'title': title,
            'summary': summary_text,
            'length': length
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notes/<int:note_id>/details', methods=['POST'])
def api_generate_details(note_id):
    """
    Generate sub-elements (formulas, flashcards, ELI10, etc.) on-demand for a note
    to optimize Gemini processing times and SQLite storage.
    """
    data = request.json or {}
    feature = data.get('feature', '')  # 'formulas', 'definitions', 'dates', 'points', 'revision', 'eli10', 'flashcards', 'summary_short', 'summary_detailed'
    
    note = get_note_by_id(note_id)
    if not note:
        return jsonify({'error': 'Note not found'}), 404
        
    raw_text = note['raw_text']
    try:
        result = ""
        field_updates = {}
        
        if feature == 'summary_short':
            result = generate_custom_summary(raw_text, 'short')
            field_updates['summary_short'] = result
        elif feature == 'summary_detailed':
            result = generate_custom_summary(raw_text, 'detailed')
            field_updates['summary_detailed'] = result
        elif feature == 'points':
            result = generate_key_points(raw_text)
            # We append keys as revision notes or store in summary/detailed dynamically
        elif feature == 'definitions':
            result = generate_definitions(raw_text)
        elif feature == 'formulas':
            result = generate_formulas(raw_text)
        elif feature == 'dates':
            result = generate_dates_and_events(raw_text)
        elif feature == 'revision':
            result = generate_revision_notes(raw_text)
        elif feature == 'eli10':
            result = explain_like_10(raw_text)
            field_updates['explain_10'] = result
        elif feature == 'flashcards':
            result = generate_flashcards(raw_text)
            field_updates['flashcards'] = result
        else:
            return jsonify({'error': f'Invalid detail feature: {feature}'}), 400
            
        if field_updates:
            update_note(note_id, **field_updates)
            
        return jsonify({'feature': feature, 'result': result})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 4. Notes CRUD (Saved Notes)
@app.route('/api/notes', methods=['GET', 'POST'])
def api_notes():
    if request.method == 'GET':
        folder_id = request.args.get('folder_id', type=int)
        search = request.args.get('search', type=str)
        # Handle "all" or specific folders
        return jsonify(get_notes(folder_id=folder_id, search_query=search))
        
    if request.method == 'POST':
        data = request.json or {}
        title = data.get('title', '').strip()
        raw_text = data.get('raw_text', '').strip()
        folder_id = data.get('folder_id')
        
        if not title or not raw_text:
            return jsonify({'error': 'Title and note text are required'}), 400
            
        note_id = create_note(title=title, raw_text=raw_text, folder_id=folder_id)
        return jsonify({'id': note_id, 'title': title})

@app.route('/api/notes/<int:note_id>', methods=['GET', 'PUT', 'DELETE'])
def api_note_detail(note_id):
    if request.method == 'GET':
        note = get_note_by_id(note_id)
        if not note:
            return jsonify({'error': 'Note not found'}), 404
        return jsonify(note)
        
    if request.method == 'PUT':
        data = request.json or {}
        update_note(
            note_id,
            title=data.get('title'),
            raw_text=data.get('raw_text'),
            folder_id=data.get('folder_id'),
            summary_short=data.get('summary_short'),
            summary_medium=data.get('summary_medium'),
            summary_detailed=data.get('summary_detailed'),
            explain_10=data.get('explain_10'),
            flashcards=data.get('flashcards')
        )
        return jsonify({'success': True})
        
    if request.method == 'DELETE':
        delete_note(note_id)
        return jsonify({'success': True})

# 5. Quiz Generator and Results
@app.route('/api/quiz/generate', methods=['POST'])
def api_quiz_generate():
    data = request.json or {}
    note_id = data.get('note_id')
    count = data.get('count', 10)
    difficulty = data.get('difficulty', 'Medium')
    
    note = get_note_by_id(note_id)
    if not note:
        return jsonify({'error': 'Original study note is required to build a quiz'}), 404
        
    try:
        quiz_json_string = generate_mcq(note['raw_text'], count, difficulty)
        questions = json.loads(quiz_json_string)
        return jsonify({'questions': questions})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/quiz/save', methods=['POST'])
def api_quiz_save():
    data = request.json or {}
    note_id = data.get('note_id')
    score = data.get('score', 0)
    total = data.get('total', 10)
    accuracy = data.get('accuracy', 0)
    time_taken = data.get('time_taken', 0) # in seconds
    quiz_content = data.get('quiz_content', '[]') # JSON MCQ questions dump
    
    note = get_note_by_id(note_id)
    title = note['title'] if note else "Study Quiz"
    
    try:
        # Get AI analysis feedback path
        feedback = analyze_performance(score, total, accuracy, time_taken, quiz_content, title)
        # Save result to DB
        result_id = save_quiz_result(note_id, score, total, accuracy, time_taken, feedback)
        return jsonify({
            'result_id': result_id,
            'feedback': feedback
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/quiz/history', methods=['GET'])
def api_quiz_history():
    note_id = request.args.get('note_id', type=int)
    return jsonify(get_quiz_results(note_id))

# 6. ChatGPT-style AI Tutor Chat endpoints
@app.route('/api/chat/sessions', methods=['GET', 'POST'])
def api_chat_sessions():
    if request.method == 'POST':
        data = request.json or {}
        title = data.get('title', 'Study Session').strip()
        session_id = create_chat_session(title)
        return jsonify({'id': session_id, 'title': title})
        
    return jsonify(get_chat_sessions())

@app.route('/api/chat/sessions/<int:session_id>', methods=['DELETE'])
def api_delete_chat_session(session_id):
    delete_chat_session(session_id)
    return jsonify({'success': True})

@app.route('/api/chat/sessions/<int:session_id>/messages', methods=['GET', 'POST'])
def api_chat_messages(session_id):
    if request.method == 'GET':
        return jsonify(get_chat_messages(session_id))
        
    if request.method == 'POST':
        data = request.json or {}
        content = data.get('content', '').strip()
        if not content:
            return jsonify({'error': 'Message content is required'}), 400
            
        # 1. Save user question
        add_chat_message(session_id, 'user', content)
        
        # 2. Get full history for this session for conversation memory
        history = get_chat_messages(session_id)
        
        try:
            # 3. Call AI Tutor Chat
            ai_response = get_tutor_response(history)
            
            # 4. Save model response
            add_chat_message(session_id, 'tutor', ai_response)
            
            return jsonify({'role': 'tutor', 'content': ai_response})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/chat/sessions/<int:session_id>/clear', methods=['POST'])
def api_clear_chat_messages(session_id):
    clear_session_messages(session_id)
    return jsonify({'success': True})

@app.route('/api/chat/practice', methods=['POST'])
def api_chat_practice():
    data = request.json or {}
    topic = data.get('topic', '').strip()
    difficulty = data.get('difficulty', 'Medium')
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
        
    try:
        practice_sheet = generate_topic_practice(topic, difficulty)
        return jsonify({'practice_sheet': practice_sheet})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 7. Settings APIs
@app.route('/api/settings', methods=['GET', 'POST'])
def api_app_settings():
    if request.method == 'POST':
        data = request.json or {}
        for k, v in data.items():
            save_setting(k, str(v))
        return jsonify({'success': True})
        
    # GET settings
    return jsonify(get_settings())

# 8. Note Search
@app.route('/api/search', methods=['GET'])
def api_search_notes():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])
    return jsonify(get_notes(search_query=query))

# 9. Exports Endpoint (PDF, TXT, MD)
@app.route('/api/export', methods=['GET'])
def api_export_note():
    note_id = request.args.get('note_id', type=int)
    fmt = request.args.get('format', 'txt').lower()
    
    if not note_id:
        return jsonify({'error': 'Note ID parameters missing'}), 400
        
    note = get_note_by_id(note_id)
    if not note:
        return jsonify({'error': 'Note not found'}), 404
        
    title = note['title']
    safe_title = secure_filename(title).replace('_', ' ')
    
    # Pre-assemble export content
    sections = [
        f"=========================================",
        f"THE FOCUS ZONE - STUDY EXPORT",
        f"Topic: {note['title']}",
        f"Date Exported: {note['date_created']}",
        f"=========================================\n"
    ]
    
    # Add Summaries if present
    if note['summary_medium']:
        sections.append(f"## STUDY SUMMARY (Medium)\n{note['summary_medium']}\n")
    elif note['summary_short']:
        sections.append(f"## STUDY SUMMARY (Short)\n{note['summary_short']}\n")
    elif note['summary_detailed']:
        sections.append(f"## STUDY SUMMARY (Detailed)\n{note['summary_detailed']}\n")
        
    if note['explain_10']:
        sections.append(f"## SIMPLIFIED ANALOGY ('Explain like I'm 10')\n{note['explain_10']}\n")
        
    if note['flashcards']:
        sections.append("## STUDY FLASHCARDS\n")
        try:
            cards = json.loads(note['flashcards'])
            for i, card in enumerate(cards, 1):
                sections.append(f"Flashcard {i}:")
                sections.append(f"Front [Q]: {card.get('front')}")
                sections.append(f"Back  [A]: {card.get('back')}\n")
        except:
            pass
            
    sections.append(f"## ORIGINAL STUDY SOURCE TEXT\n{note['raw_text']}\n")
    full_text_content = "\n".join(sections)
    
    if fmt == 'txt':
        response = make_response(full_text_content)
        response.headers["Content-Disposition"] = f"attachment; filename={secure_filename(title)}_study_guide.txt"
        response.headers["Content-type"] = "text/plain; charset=utf-8"
        return response
        
    elif fmt == 'md':
        response = make_response(full_text_content)
        response.headers["Content-Disposition"] = f"attachment; filename={secure_filename(title)}_study_guide.md"
        response.headers["Content-type"] = "text/markdown; charset=utf-8"
        return response
        
    elif fmt == 'pdf':
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{note_id}_export.pdf")
        
        try:
            # Build PDF using ReportLab Flowables
            doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
            styles = getSampleStyleSheet()
            
            # Setup custom paragraph styles
            title_style = ParagraphStyle(
                'DocTitle',
                parent=styles['Heading1'],
                fontSize=20,
                textColor=colors.HexColor('#D84A5A'), # Cozy dark-pink highlight
                spaceAfter=15,
                leading=24
            )
            
            h2_style = ParagraphStyle(
                'SectionHeader',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#A8741A'), # Warm gold/brown accent
                spaceBefore=12,
                spaceAfter=6,
                leading=18
            )
            
            body_style = ParagraphStyle(
                'PdfBody',
                parent=styles['Normal'],
                fontSize=10.5,
                textColor=colors.HexColor('#2E2E2E'),
                spaceAfter=8,
                leading=14
            )
            
            story = []
            story.append(Paragraph(f"THE FOCUS ZONE - STUDY GUIDE", title_style))
            story.append(Paragraph(f"<b>Topic:</b> {title}", body_style))
            story.append(Paragraph(f"<b>Created:</b> {note['date_created']}", body_style))
            story.append(Spacer(1, 10))
            
            # Helper to add text paragraphs formatted correctly
            def add_markdown_layout_paragraphs(text_section, heading_title):
                story.append(Paragraph(heading_title, h2_style))
                story.append(Spacer(1, 4))
                # Break text section by lines and package in paragraph lists
                paragraphs = text_section.split('\n')
                for p in paragraphs:
                    p = p.strip()
                    if p:
                        # Replace generic markdown headers in output for PDF paragraphs
                        clean_para = p.replace('**', '<b>').replace('__', '<b>').replace('*', '').replace('_', '')
                        story.append(Paragraph(clean_para, body_style))
                story.append(Spacer(1, 10))
                
            if note['summary_medium']:
                add_markdown_layout_paragraphs(note['summary_medium'], "Study Summary (Medium)")
            elif note['summary_short']:
                add_markdown_layout_paragraphs(note['summary_short'], "Study Summary (Short)")
            elif note['summary_detailed']:
                add_markdown_layout_paragraphs(note['summary_detailed'], "Study Summary (Detailed)")
                
            if note['explain_10']:
                add_markdown_layout_paragraphs(note['explain_10'], "Simplified Explanation ('Explain like I'm 10')")
                
            if note['flashcards']:
                story.append(Paragraph("Study Flashcards", h2_style))
                story.append(Spacer(1, 4))
                try:
                    cards = json.loads(note['flashcards'])
                    for idx, card in enumerate(cards, 1):
                        story.append(Paragraph(f"<b>Q{idx}:</b> {card.get('front')}", body_style))
                        story.append(Paragraph(f"<b>A{idx}:</b> {card.get('back')}", body_style))
                        story.append(Spacer(1, 4))
                except:
                    pass
                story.append(Spacer(1, 10))
                
            # Build doc
            doc.build(story)
            
            # Send file and purge temp file
            return send_file(pdf_path, as_attachment=True, download_name=f"{secure_filename(title)}_study_guide.pdf")
        except Exception as e:
            return jsonify({'error': f'Failed to compile PDF: {e}'}), 500
            
    return jsonify({'error': 'Invalid export format requested'}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
