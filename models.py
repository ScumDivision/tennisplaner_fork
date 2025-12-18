from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Teilnehmer(db.Model):
    """Teilnehmer Model für Tennis-Turniere"""
    __tablename__ = 'teilnehmer'
    
    id = db.Column(db.Integer, primary_key=True)
    lfd_nummer = db.Column(db.Integer, unique=True, nullable=False)
    geschlecht = db.Column(db.String(1), nullable=False)  # 'D' oder 'H'
    nachname = db.Column(db.String(100), nullable=False)
    vorname = db.Column(db.String(100), nullable=False)
    erstellt_am = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Teilnehmer {self.lfd_nummer}: {self.vorname} {self.nachname} ({self.geschlecht})>'
    
    def to_dict(self):
        """Konvertiert Teilnehmer zu Dictionary"""
        return {
            'id': self.id,
            'lfd_nummer': self.lfd_nummer,
            'geschlecht': self.geschlecht,
            'nachname': self.nachname,
            'vorname': self.vorname
        }


class Turnier(db.Model):
    """Turnier Model"""
    __tablename__ = 'turnier'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    datum = db.Column(db.Date, nullable=False)
    anzahl_runden = db.Column(db.Integer, nullable=False)
    mindesteinsaetze_default = db.Column(db.Integer, nullable=False, default=2)
    erstellt_am = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    runden = db.relationship('Runde', backref='turnier', cascade='all, delete-orphan')
    teilnehmer_config = db.relationship('TurnierTeilnehmer', backref='turnier', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Turnier {self.name} - {self.datum}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'datum': self.datum.isoformat(),
            'anzahl_runden': self.anzahl_runden,
            'mindesteinsaetze_default': self.mindesteinsaetze_default,
            'runden': [r.to_dict() for r in self.runden]
        }


class Runde(db.Model):
    """Runde innerhalb eines Turniers"""
    __tablename__ = 'runde'
    
    id = db.Column(db.Integer, primary_key=True)
    turnier_id = db.Column(db.Integer, db.ForeignKey('turnier.id'), nullable=False)
    runden_nummer = db.Column(db.Integer, nullable=False)
    uhrzeit = db.Column(db.String(5), nullable=False)  # Format: "HH:MM"
    anzahl_plaetze = db.Column(db.Integer, nullable=False)
    
    def __repr__(self):
        return f'<Runde {self.runden_nummer} - {self.uhrzeit}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'runden_nummer': self.runden_nummer,
            'uhrzeit': self.uhrzeit,
            'anzahl_plaetze': self.anzahl_plaetze
        }


class TurnierTeilnehmer(db.Model):
    """Verknüpfung Turnier <-> Teilnehmer mit individuellen Einstellungen"""
    __tablename__ = 'turnier_teilnehmer'
    
    id = db.Column(db.Integer, primary_key=True)
    turnier_id = db.Column(db.Integer, db.ForeignKey('turnier.id'), nullable=False)
    teilnehmer_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    mindesteinsaetze = db.Column(db.Integer, nullable=True)  # NULL = nutze Default
    
    # Relationships
    teilnehmer = db.relationship('Teilnehmer')
    
    def __repr__(self):
        return f'<TurnierTeilnehmer T:{self.turnier_id} - TN:{self.teilnehmer_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'turnier_id': self.turnier_id,
            'teilnehmer_id': self.teilnehmer_id,
            'teilnehmer': self.teilnehmer.to_dict(),
            'mindesteinsaetze': self.mindesteinsaetze
        }


class Paarung(db.Model):
    """Ein Spiel (2 Paarungen gegeneinander) in einer Runde"""
    __tablename__ = 'paarung'
    
    id = db.Column(db.Integer, primary_key=True)
    turnier_id = db.Column(db.Integer, db.ForeignKey('turnier.id'), nullable=False)
    runden_nummer = db.Column(db.Integer, nullable=False)
    platz_nummer = db.Column(db.Integer, nullable=False)
    
    # Paarung 1
    dame1_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    herr1_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    
    # Paarung 2 (Gegner)
    dame2_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    herr2_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    
    # Relationships
    turnier = db.relationship('Turnier', backref='paarungen')
    dame1 = db.relationship('Teilnehmer', foreign_keys=[dame1_id])
    herr1 = db.relationship('Teilnehmer', foreign_keys=[herr1_id])
    dame2 = db.relationship('Teilnehmer', foreign_keys=[dame2_id])
    herr2 = db.relationship('Teilnehmer', foreign_keys=[herr2_id])
    
    def __repr__(self):
        return f'<Paarung R{self.runden_nummer}/P{self.platz_nummer}: (D{self.dame1_id}+H{self.herr1_id}) vs (D{self.dame2_id}+H{self.herr2_id})>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'runden_nummer': self.runden_nummer,
            'platz_nummer': self.platz_nummer,
            'paarung1': {
                'dame': self.dame1.to_dict(),
                'herr': self.herr1.to_dict()
            },
            'paarung2': {
                'dame': self.dame2.to_dict(),
                'herr': self.herr2.to_dict()
            }
        }


class Wunschpaarung(db.Model):
    """Wunschpaarung für ein Turnier"""
    __tablename__ = 'wunschpaarung'
    
    id = db.Column(db.Integer, primary_key=True)
    turnier_id = db.Column(db.Integer, db.ForeignKey('turnier.id'), nullable=False)
    dame_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    herr_id = db.Column(db.Integer, db.ForeignKey('teilnehmer.id'), nullable=False)
    
    # Relationships
    turnier = db.relationship('Turnier', backref='wunschpaarungen')
    dame = db.relationship('Teilnehmer', foreign_keys=[dame_id])
    herr = db.relationship('Teilnehmer', foreign_keys=[herr_id])
    
    def __repr__(self):
        return f'<Wunschpaarung T{self.turnier_id}: D{self.dame_id}+H{self.herr_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'dame': self.dame.to_dict(),
            'herr': self.herr.to_dict()
        }