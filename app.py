from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
import pandas as pd
import os
from models import db, Teilnehmer, Turnier, Runde, TurnierTeilnehmer, Paarung, Wunschpaarung
from paarung_generator import PaarungsGenerator
from pdf_generator import PaarungsplanPDF

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tennis_planner.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'

db.init_app(app)

# Uploads-Ordner erstellen falls nicht vorhanden
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route('/')
def index():
    """Hauptseite mit Übersicht"""
    return render_template('index.html')


@app.route('/teilnehmer')
def teilnehmer_liste():
    """Zeigt alle Teilnehmer"""
    teilnehmer = Teilnehmer.query.order_by(Teilnehmer.lfd_nummer).all()
    return render_template('teilnehmer.html', teilnehmer=teilnehmer)


@app.route('/api/teilnehmer', methods=['GET'])
def api_get_teilnehmer():
    """API: Alle Teilnehmer als JSON"""
    teilnehmer = Teilnehmer.query.order_by(Teilnehmer.lfd_nummer).all()
    return jsonify([t.to_dict() for t in teilnehmer])


@app.route('/api/teilnehmer', methods=['POST'])
def api_create_teilnehmer():
    """API: Neuen Teilnehmer anlegen"""
    data = request.json
    
    # Validierung
    if not all(k in data for k in ['lfd_nummer', 'geschlecht', 'nachname', 'vorname']):
        return jsonify({'error': 'Fehlende Pflichtfelder'}), 400
    
    if data['geschlecht'] not in ['D', 'H']:
        return jsonify({'error': 'Geschlecht muss D oder H sein'}), 400
    
    # Prüfen ob lfd_nummer bereits existiert
    if Teilnehmer.query.filter_by(lfd_nummer=data['lfd_nummer']).first():
        return jsonify({'error': 'Laufende Nummer bereits vergeben'}), 400
    
    teilnehmer = Teilnehmer(
        lfd_nummer=data['lfd_nummer'],
        geschlecht=data['geschlecht'],
        nachname=data['nachname'],
        vorname=data['vorname']
    )
    
    db.session.add(teilnehmer)
    db.session.commit()
    
    return jsonify(teilnehmer.to_dict()), 201


@app.route('/api/teilnehmer/<int:id>', methods=['PUT'])
def api_update_teilnehmer(id):
    """API: Teilnehmer bearbeiten"""
    teilnehmer = Teilnehmer.query.get_or_404(id)
    data = request.json
    
    # Validierung Geschlecht
    if 'geschlecht' in data and data['geschlecht'] not in ['D', 'H']:
        return jsonify({'error': 'Geschlecht muss D oder H sein'}), 400
    
    # Prüfen ob neue lfd_nummer bereits existiert (bei anderem Teilnehmer)
    if 'lfd_nummer' in data:
        existing = Teilnehmer.query.filter_by(lfd_nummer=data['lfd_nummer']).first()
        if existing and existing.id != id:
            return jsonify({'error': 'Laufende Nummer bereits vergeben'}), 400
    
    # Update
    if 'lfd_nummer' in data:
        teilnehmer.lfd_nummer = data['lfd_nummer']
    if 'geschlecht' in data:
        teilnehmer.geschlecht = data['geschlecht']
    if 'nachname' in data:
        teilnehmer.nachname = data['nachname']
    if 'vorname' in data:
        teilnehmer.vorname = data['vorname']
    
    db.session.commit()
    return jsonify(teilnehmer.to_dict())


@app.route('/api/teilnehmer/<int:id>', methods=['DELETE'])
def api_delete_teilnehmer(id):
    """API: Teilnehmer löschen"""
    teilnehmer = Teilnehmer.query.get_or_404(id)
    db.session.delete(teilnehmer)
    db.session.commit()
    return '', 204


@app.route('/api/teilnehmer/import', methods=['POST'])
def api_import_csv():
    """API: Teilnehmer aus CSV importieren"""
    if 'file' not in request.files:
        return jsonify({'error': 'Keine Datei hochgeladen'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Keine Datei ausgewählt'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Nur CSV-Dateien erlaubt'}), 400
    
    try:
        # CSV einlesen
        df = pd.read_csv(file, encoding='utf-8')
        
        # Spalten validieren
        expected_cols = ['lfd_Nummer', 'Dame_Herre', 'Nachname', 'Vorname']
        if not all(col in df.columns for col in expected_cols):
            return jsonify({'error': f'CSV muss folgende Spalten haben: {", ".join(expected_cols)}'}), 400
        
        imported = 0
        errors = []
        
        for idx, row in df.iterrows():
            # Geschlecht normalisieren
            geschlecht = str(row['Dame_Herre']).strip().upper()[0]
            if geschlecht not in ['D', 'H']:
                errors.append(f'Zeile {idx+2}: Ungültiges Geschlecht "{row["Dame_Herre"]}"')
                continue
            
            # Prüfen ob bereits vorhanden
            if Teilnehmer.query.filter_by(lfd_nummer=int(row['lfd_Nummer'])).first():
                errors.append(f'Zeile {idx+2}: Lfd. Nummer {row["lfd_Nummer"]} bereits vorhanden')
                continue
            
            teilnehmer = Teilnehmer(
                lfd_nummer=int(row['lfd_Nummer']),
                geschlecht=geschlecht,
                nachname=str(row['Nachname']).strip(),
                vorname=str(row['Vorname']).strip()
            )
            db.session.add(teilnehmer)
            imported += 1
        
        db.session.commit()
        
        return jsonify({
            'imported': imported,
            'errors': errors
        })
        
    except Exception as e:
        return jsonify({'error': f'Fehler beim Import: {str(e)}'}), 500


@app.route('/turniere')
def turniere_liste():
    """Zeigt alle Turniere"""
    turniere = Turnier.query.order_by(Turnier.datum.desc()).all()
    return render_template('turniere.html', turniere=turniere)


@app.route('/turnier/<int:id>')
def turnier_detail(id):
    """Zeigt Details eines Turniers"""
    turnier = Turnier.query.get_or_404(id)
    teilnehmer = Teilnehmer.query.order_by(Teilnehmer.lfd_nummer).all()
    return render_template('turnier_detail.html', turnier=turnier, teilnehmer=teilnehmer)


@app.route('/api/turniere', methods=['GET'])
def api_get_turniere():
    """API: Alle Turniere als JSON"""
    turniere = Turnier.query.order_by(Turnier.datum.desc()).all()
    return jsonify([t.to_dict() for t in turniere])


@app.route('/api/turniere', methods=['POST'])
def api_create_turnier():
    """API: Neues Turnier anlegen"""
    data = request.json
    
    # Validierung
    required = ['name', 'datum', 'anzahl_runden', 'mindesteinsaetze_default', 'runden']
    if not all(k in data for k in required):
        return jsonify({'error': 'Fehlende Pflichtfelder'}), 400
    
    from datetime import datetime as dt
    
    try:
        turnier = Turnier(
            name=data['name'],
            datum=dt.fromisoformat(data['datum']),
            anzahl_runden=data['anzahl_runden'],
            mindesteinsaetze_default=data['mindesteinsaetze_default']
        )
        
        # Runden hinzufügen
        for runde_data in data['runden']:
            runde = Runde(
                runden_nummer=runde_data['runden_nummer'],
                uhrzeit=runde_data['uhrzeit'],
                anzahl_plaetze=runde_data['anzahl_plaetze']
            )
            turnier.runden.append(runde)
        
        db.session.add(turnier)
        db.session.commit()
        
        return jsonify(turnier.to_dict()), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Fehler beim Erstellen: {str(e)}'}), 500


@app.route('/api/turniere/<int:id>', methods=['DELETE'])
def api_delete_turnier(id):
    """API: Turnier löschen"""
    turnier = Turnier.query.get_or_404(id)
    db.session.delete(turnier)
    db.session.commit()
    return '', 204


@app.route('/api/turniere/<int:id>/teilnehmer', methods=['POST'])
def api_add_turnier_teilnehmer(id):
    """API: Teilnehmer zu Turnier hinzufügen"""
    turnier = Turnier.query.get_or_404(id)
    data = request.json
    
    if 'teilnehmer_ids' not in data:
        return jsonify({'error': 'teilnehmer_ids erforderlich'}), 400
    
    for teilnehmer_id in data['teilnehmer_ids']:
        # Prüfen ob bereits vorhanden
        existing = TurnierTeilnehmer.query.filter_by(
            turnier_id=id,
            teilnehmer_id=teilnehmer_id
        ).first()
        
        if not existing:
            tt = TurnierTeilnehmer(
                turnier_id=id,
                teilnehmer_id=teilnehmer_id,
                mindesteinsaetze=None  # Nutze Default
            )
            db.session.add(tt)
    
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/turniere/<int:turnier_id>/teilnehmer/<int:teilnehmer_id>', methods=['PUT'])
def api_update_turnier_teilnehmer(turnier_id, teilnehmer_id):
    """API: Mindesteinsätze eines Teilnehmers überschreiben"""
    tt = TurnierTeilnehmer.query.filter_by(
        turnier_id=turnier_id,
        teilnehmer_id=teilnehmer_id
    ).first_or_404()
    
    data = request.json
    if 'mindesteinsaetze' in data:
        tt.mindesteinsaetze = data['mindesteinsaetze'] if data['mindesteinsaetze'] else None
    
    db.session.commit()
    return jsonify(tt.to_dict())


@app.route('/api/turniere/<int:turnier_id>/teilnehmer/<int:teilnehmer_id>', methods=['DELETE'])
def api_remove_turnier_teilnehmer(turnier_id, teilnehmer_id):
    """API: Teilnehmer aus Turnier entfernen"""
    tt = TurnierTeilnehmer.query.filter_by(
        turnier_id=turnier_id,
        teilnehmer_id=teilnehmer_id
    ).first_or_404()
    
    db.session.delete(tt)
    db.session.commit()
    return '', 204


@app.route('/api/turniere/<int:id>/wunschpaarungen', methods=['GET'])
def api_get_wunschpaarungen(id):
    """API: Alle Wunschpaarungen für ein Turnier"""
    wunschpaarungen = Wunschpaarung.query.filter_by(turnier_id=id).all()
    return jsonify([wp.to_dict() for wp in wunschpaarungen])


@app.route('/api/turniere/<int:id>/wunschpaarungen', methods=['POST'])
def api_add_wunschpaarung(id):
    """API: Wunschpaarung hinzufügen"""
    data = request.json
    
    if 'dame_id' not in data or 'herr_id' not in data:
        return jsonify({'error': 'dame_id und herr_id erforderlich'}), 400
    
    # Validierung: Dame muss D sein, Herr muss H sein
    dame = Teilnehmer.query.get(data['dame_id'])
    herr = Teilnehmer.query.get(data['herr_id'])
    
    if not dame or dame.geschlecht != 'D':
        return jsonify({'error': 'Ungültige Dame'}), 400
    if not herr or herr.geschlecht != 'H':
        return jsonify({'error': 'Ungültiger Herr'}), 400
    
    # Prüfen ob bereits vorhanden
    existing = Wunschpaarung.query.filter_by(
        turnier_id=id,
        dame_id=data['dame_id'],
        herr_id=data['herr_id']
    ).first()
    
    if existing:
        return jsonify({'error': 'Wunschpaarung bereits vorhanden'}), 400
    
    wp = Wunschpaarung(
        turnier_id=id,
        dame_id=data['dame_id'],
        herr_id=data['herr_id']
    )
    db.session.add(wp)
    db.session.commit()
    
    return jsonify(wp.to_dict()), 201


@app.route('/api/turniere/<int:id>/wunschpaarungen/<int:wp_id>', methods=['DELETE'])
def api_delete_wunschpaarung(id, wp_id):
    """API: Wunschpaarung löschen"""
    wp = Wunschpaarung.query.filter_by(id=wp_id, turnier_id=id).first_or_404()
    db.session.delete(wp)
    db.session.commit()
    return '', 204


@app.route('/api/turniere/<int:id>/paarungen/generieren', methods=['POST'])
def api_generiere_paarungen(id):
    """API: Paarungen generieren (2vs2 Format)"""
    turnier = Turnier.query.get_or_404(id)
    
    # Alte Paarungen löschen
    Paarung.query.filter_by(turnier_id=id).delete()
    
    # Daten sammeln
    teilnehmer_config = TurnierTeilnehmer.query.filter_by(turnier_id=id).all()
    wunschpaarungen = Wunschpaarung.query.filter_by(turnier_id=id).all()
    runden_info = [(r.runden_nummer, r.anzahl_plaetze) for r in turnier.runden]
    
    # Validierung
    if len(teilnehmer_config) < 4:
        return jsonify({'error': 'Mindestens 4 Teilnehmer erforderlich (2 Damen + 2 Herren)'}), 400
    
    try:
        # Generator starten
        generator = PaarungsGenerator(turnier, teilnehmer_config, wunschpaarungen, runden_info)
        paarungen = generator.generiere_paarungen(max_versuche=200)
        
        # Paarungen speichern
        for runden_nummer, platz_nummer, dame1_id, herr1_id, dame2_id, herr2_id in paarungen:
            paarung = Paarung(
                turnier_id=id,
                runden_nummer=runden_nummer,
                platz_nummer=platz_nummer,
                dame1_id=dame1_id,
                herr1_id=herr1_id,
                dame2_id=dame2_id,
                herr2_id=herr2_id
            )
            db.session.add(paarung)
        
        db.session.commit()
        
        # Statistiken
        alle_paarungen = set()
        for _, _, d1, h1, d2, h2 in paarungen:
            alle_paarungen.add((d1, h1))
            alle_paarungen.add((d2, h2))
        
        wunsch_set = {(wp.dame_id, wp.herr_id) for wp in wunschpaarungen}
        platzierte = len(wunsch_set.intersection(alle_paarungen))
        
        stats = {
            'anzahl_spiele': len(paarungen),
            'anzahl_paarungen': len(alle_paarungen),
            'platzierte_wunschpaarungen': platzierte,
            'wiederholungen': (len(paarungen) * 2) - len(alle_paarungen)
        }
        
        return jsonify(stats), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Unerwarteter Fehler: {str(e)}'}), 500


@app.route('/api/turniere/<int:id>/paarungen', methods=['GET'])
def api_get_paarungen(id):
    """API: Alle Paarungen für ein Turnier"""
    paarungen = Paarung.query.filter_by(turnier_id=id).order_by(
        Paarung.runden_nummer, Paarung.platz_nummer
    ).all()
    return jsonify([p.to_dict() for p in paarungen])


@app.route('/api/turniere/<int:id>/paarungen/pdf', methods=['GET'])
def api_export_paarungen_pdf(id):
    """API: Paarungsplan als PDF exportieren"""
    turnier = Turnier.query.get_or_404(id)
    paarungen = Paarung.query.filter_by(turnier_id=id).order_by(
        Paarung.runden_nummer, Paarung.platz_nummer
    ).all()
    
    if not paarungen:
        return jsonify({'error': 'Keine Paarungen vorhanden'}), 404
    
    # PDF generieren
    pdf_gen = PaarungsplanPDF(turnier, paarungen)
    pdf_buffer = pdf_gen.generiere()
    
    # Dateiname
    filename = f"Paarungsplan_{turnier.name.replace(' ', '_')}_{turnier.datum.strftime('%Y%m%d')}.pdf"
    
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)