"""
Paarungs-Algorithmus für Tennis Mixed Doppel (2vs2)
"""
import random
from collections import defaultdict
from typing import Dict, List, Set, Tuple


class PaarungsGenerator:
    """Generiert Paarungen für ein Tennis-Turnier (2 Paarungen pro Platz)"""
    
    def __init__(self, turnier, teilnehmer_config, wunschpaarungen, runden_info):
        """
        Args:
            turnier: Turnier-Objekt
            teilnehmer_config: Liste von TurnierTeilnehmer
            wunschpaarungen: Liste von Wunschpaarung
            runden_info: Liste von (runden_nummer, anzahl_plaetze)
        """
        self.turnier = turnier
        self.teilnehmer_config = {tc.teilnehmer_id: tc for tc in teilnehmer_config}
        self.wunschpaarungen = wunschpaarungen
        self.runden_info = runden_info
        
        # Teilnehmer nach Geschlecht trennen
        self.damen = [tc.teilnehmer for tc in teilnehmer_config if tc.teilnehmer.geschlecht == 'D']
        self.herren = [tc.teilnehmer for tc in teilnehmer_config if tc.teilnehmer.geschlecht == 'H']
        
        # Tracking
        self.verwendete_paarungen: Set[Tuple[int, int]] = set()  # (dame_id, herr_id)
        self.einsaetze: Dict[int, int] = defaultdict(int)
        
    def validiere_teilnehmerzahl(self) -> Tuple[bool, str]:
        """Prüft ob genug Teilnehmer vorhanden sind"""
        # Berechne benötigte Spieler
        total_plaetze = sum(plaetze for _, plaetze in self.runden_info)
        
        # Pro Platz: 2 Damen + 2 Herren
        # Mit Mindesteinsatz: benötigte = total_plaetze * 2 / durchschnittlicher_mindesteinsatz
        min_einsaetze = [self.get_mindesteinsaetze(tid) for tid in self.teilnehmer_config.keys()]
        avg_einsatz = sum(min_einsaetze) / len(min_einsaetze) if min_einsaetze else 1
        
        min_damen = max(2, int(total_plaetze * 2 / avg_einsatz))
        min_herren = max(2, int(total_plaetze * 2 / avg_einsatz))
        
        if len(self.damen) < min_damen:
            return False, f"Zu wenig Damen: {len(self.damen)} vorhanden, ca. {min_damen} benötigt"
        
        if len(self.herren) < min_herren:
            return False, f"Zu wenig Herren: {len(self.herren)} vorhanden, ca. {min_herren} benötigt"
        
        return True, "OK"
    
    def get_mindesteinsaetze(self, teilnehmer_id: int) -> int:
        """Gibt Mindesteinsätze für Teilnehmer zurück"""
        tc = self.teilnehmer_config.get(teilnehmer_id)
        if tc and tc.mindesteinsaetze is not None:
            return tc.mindesteinsaetze
        return self.turnier.mindesteinsaetze_default
    
    def paarung_bereits_verwendet(self, dame_id: int, herr_id: int) -> bool:
        """Prüft ob Paarung bereits existiert"""
        return (dame_id, herr_id) in self.verwendete_paarungen
    
    def markiere_paarung(self, dame_id: int, herr_id: int):
        """Markiert Paarung als verwendet"""
        self.verwendete_paarungen.add((dame_id, herr_id))
        self.einsaetze[dame_id] += 1
        self.einsaetze[herr_id] += 1
    
    def braucht_noch_einsaetze(self, teilnehmer_id: int) -> bool:
        """Prüft ob Teilnehmer noch Einsätze braucht"""
        aktuell = self.einsaetze[teilnehmer_id]
        soll = self.get_mindesteinsaetze(teilnehmer_id)
        return aktuell < soll
    
    def finde_partner(self, dame, verfuegbare_herren: List, bereits_auf_platz: Set[int]) -> int:
        """Findet besten Partner für eine Dame"""
        # Filter: Nicht bereits auf diesem Platz
        pool = [h for h in verfuegbare_herren if h.id not in bereits_auf_platz]
        
        if not pool:
            return None
        
        # Priorisiere: Herren die noch Einsätze brauchen
        herren_mit_bedarf = [h for h in pool if self.braucht_noch_einsaetze(h.id)]
        
        # Priorisiere: Neue Paarungen
        neue_partner = [h for h in (herren_mit_bedarf or pool) 
                       if not self.paarung_bereits_verwendet(dame.id, h.id)]
        
        final_pool = neue_partner if neue_partner else (herren_mit_bedarf or pool)
        
        return random.choice(final_pool).id if final_pool else None
    
    def generiere_paarungen(self, max_versuche: int = 200) -> List[Tuple[int, int, int, int, int, int]]:
        """
        Generiert Paarungen für alle Runden (2vs2 Format)
        
        Returns:
            Liste von (runden_nummer, platz_nummer, dame1_id, herr1_id, dame2_id, herr2_id)
        """
        # Validierung
        valid, msg = self.validiere_teilnehmerzahl()
        if not valid:
            raise ValueError(msg)
        
        beste_paarungen = None
        beste_score = -1
        
        for versuch in range(max_versuche):
            try:
                paarungen = self._generiere_versuch()
                score = self._bewerte_paarungen(paarungen)
                
                if score > beste_score:
                    beste_score = score
                    beste_paarungen = paarungen
                
                # Perfekte Lösung?
                if self._ist_perfekt(paarungen):
                    break
                    
            except Exception:
                continue
        
        if not beste_paarungen:
            raise ValueError("Konnte keine gültige Lösung finden. Versuche mehr Teilnehmer oder weniger Runden.")
        
        return beste_paarungen
    
    def _generiere_versuch(self) -> List[Tuple[int, int, int, int, int, int]]:
        """Ein Versuch Paarungen zu generieren (2vs2)"""
        # Reset
        self.verwendete_paarungen.clear()
        self.einsaetze.clear()
        
        paarungen = []
        
        # Wunschpaarungen-Map
        wunsch_map = {(wp.dame_id, wp.herr_id): True for wp in self.wunschpaarungen}
        platzierte_wunschpaarungen = set()
        
        # Runden durchgehen
        for runden_nummer, anzahl_plaetze in self.runden_info:
            # Pool der verfügbaren Spieler für diese Runde
            verfuegbare_damen = [d for d in self.damen if self.braucht_noch_einsaetze(d.id)]
            verfuegbare_herren = [h for h in self.herren if self.braucht_noch_einsaetze(h.id)]
            
            # Wenn niemand mehr Einsätze braucht, nehme alle
            if not verfuegbare_damen:
                verfuegbare_damen = list(self.damen)
            if not verfuegbare_herren:
                verfuegbare_herren = list(self.herren)
            
            random.shuffle(verfuegbare_damen)
            random.shuffle(verfuegbare_herren)
            
            for platz_nummer in range(1, anzahl_plaetze + 1):
                # Brauchen 2 Damen + 2 Herren
                if len(verfuegbare_damen) < 2 or len(verfuegbare_herren) < 2:
                    break
                
                # Versuche Wunschpaarung zu platzieren
                wunsch_gefunden = False
                for dame in list(verfuegbare_damen):
                    for herr in list(verfuegbare_herren):
                        key = (dame.id, herr.id)
                        if key in wunsch_map and key not in platzierte_wunschpaarungen:
                            if not self.paarung_bereits_verwendet(dame.id, herr.id):
                                # Paarung 1 = Wunschpaarung
                                dame1, herr1 = dame, herr
                                
                                # Paarung 2 = Gegner
                                verbleibende_damen = [d for d in verfuegbare_damen if d.id != dame1.id]
                                verbleibende_herren = [h for h in verfuegbare_herren if h.id != herr1.id]
                                
                                if verbleibende_damen and verbleibende_herren:
                                    dame2 = verbleibende_damen[0]
                                    herr2_id = self.finde_partner(dame2, verbleibende_herren, {herr1.id})
                                    
                                    if herr2_id:
                                        herr2 = next(h for h in verbleibende_herren if h.id == herr2_id)
                                        
                                        paarungen.append((
                                            runden_nummer, platz_nummer,
                                            dame1.id, herr1.id,
                                            dame2.id, herr2.id
                                        ))
                                        
                                        self.markiere_paarung(dame1.id, herr1.id)
                                        self.markiere_paarung(dame2.id, herr2.id)
                                        platzierte_wunschpaarungen.add(key)
                                        
                                        verfuegbare_damen.remove(dame1)
                                        verfuegbare_damen.remove(dame2)
                                        verfuegbare_herren.remove(herr1)
                                        verfuegbare_herren.remove(herr2)
                                        
                                        wunsch_gefunden = True
                                        break
                    if wunsch_gefunden:
                        break
                
                if wunsch_gefunden:
                    continue
                
                # Normale Paarung (keine Wunschpaarung)
                if len(verfuegbare_damen) >= 2 and len(verfuegbare_herren) >= 2:
                    dame1 = verfuegbare_damen.pop(0)
                    herr1_id = self.finde_partner(dame1, verfuegbare_herren, set())
                    
                    if not herr1_id:
                        continue
                    
                    herr1 = next(h for h in verfuegbare_herren if h.id == herr1_id)
                    verfuegbare_herren.remove(herr1)
                    
                    # Paarung 2
                    dame2 = verfuegbare_damen.pop(0)
                    herr2_id = self.finde_partner(dame2, verfuegbare_herren, {herr1.id})
                    
                    if not herr2_id:
                        continue
                    
                    herr2 = next(h for h in verfuegbare_herren if h.id == herr2_id)
                    verfuegbare_herren.remove(herr2)
                    
                    paarungen.append((
                        runden_nummer, platz_nummer,
                        dame1.id, herr1.id,
                        dame2.id, herr2.id
                    ))
                    
                    self.markiere_paarung(dame1.id, herr1.id)
                    self.markiere_paarung(dame2.id, herr2.id)
        
        return paarungen
    
    def _bewerte_paarungen(self, paarungen: List) -> float:
        """Bewertet die Qualität der Paarungen"""
        if not paarungen:
            return 0
        
        score = 0
        
        # Bonus für platzierte Wunschpaarungen
        wunsch_set = {(wp.dame_id, wp.herr_id) for wp in self.wunschpaarungen}
        for _, _, d1, h1, d2, h2 in paarungen:
            if (d1, h1) in wunsch_set or (d2, h2) in wunsch_set:
                score += 100
        
        # Bonus für keine Wiederholungen
        alle_paarungen = set()
        for _, _, d1, h1, d2, h2 in paarungen:
            alle_paarungen.add((d1, h1))
            alle_paarungen.add((d2, h2))
        
        if len(alle_paarungen) == len(paarungen) * 2:
            score += 50
        
        # Einsätze bewerten
        einsaetze = defaultdict(int)
        for _, _, d1, h1, d2, h2 in paarungen:
            einsaetze[d1] += 1
            einsaetze[h1] += 1
            einsaetze[d2] += 1
            einsaetze[h2] += 1
        
        for tn_id in self.teilnehmer_config.keys():
            soll = self.get_mindesteinsaetze(tn_id)
            ist = einsaetze[tn_id]
            if ist >= soll:
                score += 10
            else:
                score -= abs(soll - ist) * 5
        
        return score
    
    def _ist_perfekt(self, paarungen: List) -> bool:
        """Prüft ob Lösung perfekt ist"""
        # Alle Wunschpaarungen platziert?
        wunsch_set = {(wp.dame_id, wp.herr_id) for wp in self.wunschpaarungen}
        alle_paarungen = set()
        for _, _, d1, h1, d2, h2 in paarungen:
            alle_paarungen.add((d1, h1))
            alle_paarungen.add((d2, h2))
        
        if not wunsch_set.issubset(alle_paarungen):
            return False
        
        # Keine Wiederholungen?
        if len(alle_paarungen) != len(paarungen) * 2:
            return False
        
        # Alle Mindesteinsätze erfüllt?
        einsaetze = defaultdict(int)
        for _, _, d1, h1, d2, h2 in paarungen:
            einsaetze[d1] += 1
            einsaetze[h1] += 1
            einsaetze[d2] += 1
            einsaetze[h2] += 1
        
        for tn_id in self.teilnehmer_config.keys():
            soll = self.get_mindesteinsaetze(tn_id)
            ist = einsaetze[tn_id]
            if ist < soll:
                return False
        
        return True