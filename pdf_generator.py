"""
PDF-Generator für Turnier-Paarungspläne
"""
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class PaarungsplanPDF:
    """Generiert PDF für Turnier-Paarungsplan"""
    
    def __init__(self, turnier, paarungen):
        self.turnier = turnier
        self.paarungen = paarungen
        self.buffer = BytesIO()
        
    def generiere(self):
        """Generiert PDF und gibt BytesIO zurück"""
        doc = SimpleDocTemplate(
            self.buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        styles = getSampleStyleSheet()
        
        # Titel
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12
        )
        
        story.append(Paragraph(f"🎾 {self.turnier.name}", title_style))
        story.append(Paragraph(f"Datum: {self.turnier.datum.strftime('%d.%m.%Y')}", styles['Normal']))
        story.append(Spacer(1, 0.5*cm))
        
        # Nach Runden gruppieren
        runden_map = {}
        for p in self.paarungen:
            if p.runden_nummer not in runden_map:
                runden_map[p.runden_nummer] = []
            runden_map[p.runden_nummer].append(p)
        
        # Runden durchgehen
        for runden_nummer in sorted(runden_map.keys()):
            # Runden-Überschrift
            story.append(Paragraph(f"<b>Runde {runden_nummer}</b>", styles['Heading2']))
            
            # Finde zugehörige Runde für Uhrzeit
            runde = next((r for r in self.turnier.runden if r.runden_nummer == runden_nummer), None)
            if runde:
                story.append(Paragraph(f"Uhrzeit: {runde.uhrzeit} Uhr", styles['Normal']))
            
            story.append(Spacer(1, 0.3*cm))
            
            # Paarungen für diese Runde
            paarungen_runde = sorted(runden_map[runden_nummer], key=lambda x: x.platz_nummer)
            
            # Tabelle erstellen
            data = [['Platz', 'Paarung 1', 'vs', 'Paarung 2']]
            
            for p in paarungen_runde:
                paarung1 = f"{p.dame1.vorname} {p.dame1.nachname}\n+ {p.herr1.vorname} {p.herr1.nachname}"
                paarung2 = f"{p.dame2.vorname} {p.dame2.nachname}\n+ {p.herr2.vorname} {p.herr2.nachname}"
                
                data.append([
                    f"Platz {p.platz_nummer}",
                    paarung1,
                    'VS',
                    paarung2
                ])
            
            # Tabelle stylen
            table = Table(data, colWidths=[2.5*cm, 6.5*cm, 1.5*cm, 6.5*cm])
            table.setStyle(TableStyle([
                # Header
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                
                # Body
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # Platz zentriert
                ('ALIGN', (2, 1), (2, -1), 'CENTER'),  # VS zentriert
                ('FONTNAME', (2, 1), (2, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (2, 1), (2, -1), 12),
                ('VALIGN', (0, 1), (-1, -1), 'MIDDLE'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
                
                # Padding
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 1), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 10),
            ]))
            
            story.append(table)
            story.append(Spacer(1, 0.8*cm))
        
        # PDF bauen
        doc.build(story)
        self.buffer.seek(0)
        return self.buffer