//! Alle Texte des Spiels.

/// Anfangsbuchstaben A-N passen zu den Buchstaben-Sprites.
pub const NAMES: [&str; 14] = [
    "Anna", "Bruno", "Carla", "Dora", "Emil", "Frida", "Greta", "Hugo", "Ida", "Jonas", "Klara",
    "Lena", "Max", "Nora",
];

/// Reihenfolge passt zu den Bodenkacheln in tools/gen_gfx.py.
pub const ROOM_NAMES: [&str; 9] = [
    "Küche", "Bad", "Salon", "Büro", "Flur", "Schlafzimmer", "Bibliothek", "Esszimmer", "Wintergarten",
];

pub const ROOM_IN: [&str; 9] = [
    "in der Küche", "im Bad", "im Salon", "im Büro", "im Flur", "im Schlafzimmer", "in der Bibliothek",
    "im Esszimmer", "im Wintergarten",
];

pub const OBJ_DAT: [&str; 8] = [
    "", "einem Stuhl", "einem Bett", "einem Teppich", "einer Pflanze", "einem Tisch", "einem Regal",
    "einem Fernseher",
];

pub const ON_TEXT: [&str; 4] = ["", "Saß auf einem Stuhl.", "Lag auf einem Bett.", "Stand auf einem Teppich."];

pub const LEVEL_NAMES: [&str; 4] = ["Leicht", "Mittel", "Schwer", "Experte"];
pub const LEVEL_LONG: [&str; 4] = ["Leicht (5×5)", "Mittel (6×6)", "Schwer (6×6)", "Experte (7×7)"];

pub const PAUSE_ITEMS: [&str; 5] = ["Weiter", "Tipp", "Regeln", "Fall neu beginnen", "Zur Fallübersicht"];

pub const RULES: [(&str, &str); 5] = [
    (
        "Ein Mord ist geschehen!",
        "Im Haus wurde jemand ermordet. Setze alle Personen – die Verdächtigen und das Opfer – so in den Grundriss, dass alle Hinweise stimmen. Stehen alle richtig, ist der Fall gelöst.",
    ),
    (
        "Wer stand wo?",
        "In jeder Zeile und in jeder Spalte steht genau eine Person.\n\nAuf Stuhl, Bett und Teppich darf man stehen, auf Pflanze, Tisch, Regal und Fernseher nicht.",
    ),
    (
        "Die Hinweise",
        "Alle Hinweise sind wahr. „Neben“ heißt: direkt waagrecht oder senkrecht daneben, im selben Raum.\n\nFenster gibt es nur in den Außenwänden. Wer an einem Fenster stand, stand auf dem Feld direkt davor.",
    ),
    (
        "Der Täter",
        "Der Täter war allein mit dem Opfer in einem Raum – im Raum des Opfers stehen also genau zwei Personen.\n\nDas Opfer hat keine eigenen Hinweise: Sein Platz ergibt sich aus den Hinweisen der anderen.",
    ),
    (
        "Steuerung",
        "Steuerkreuz: Feld wählen\nA: Person setzen oder aufnehmen\nB: Feld durchstreichen (Notiz)\nL / R: Person wechseln\nSTART: Pause mit Tipp und Regeln\nGraue Kreuze: Zeile und Spalte einer gesetzten Person.",
    ),
];
