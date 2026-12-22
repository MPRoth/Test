//! Spieldaten: Klassen, Gegner, Quests, Ausruestung.

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Class {
    Warrior,
    Mage,
    Priest,
}

impl Class {
    pub fn from_u8(v: u8) -> Class {
        match v {
            1 => Class::Mage,
            2 => Class::Priest,
            _ => Class::Warrior,
        }
    }
    pub fn to_u8(self) -> u8 {
        self as u8
    }
    pub fn name(self) -> &'static str {
        match self {
            Class::Warrior => "Krieger",
            Class::Mage => "Magier",
            Class::Priest => "Priester",
        }
    }
    pub fn description(self) -> &'static str {
        match self {
            Class::Warrior => {
                "Viel Leben, kämpft im Nahkampf. Baut im Kampf Wut auf und setzt sie für starke Angriffe ein."
            }
            Class::Mage => {
                "Wenig Leben, großer Schaden aus der Ferne. Frost bremst Gegner, Feuer verbrennt sie."
            }
            Class::Priest => {
                "Kämpft mit heiligem Licht aus der Ferne und kann sich selbst heilen."
            }
        }
    }
    pub fn uses_rage(self) -> bool {
        self == Class::Warrior
    }
    pub fn base_hp(self, level: i32) -> i32 {
        match self {
            Class::Warrior => 120 + 20 * (level - 1),
            Class::Mage => 80 + 13 * (level - 1),
            Class::Priest => 95 + 15 * (level - 1),
        }
    }
    pub fn base_res(self, level: i32) -> i32 {
        match self {
            Class::Warrior => 100,
            _ => 100 + 15 * (level - 1),
        }
    }
    pub fn base_atk(self, level: i32) -> i32 {
        match self {
            Class::Warrior => 10 + 3 * (level - 1),
            Class::Mage => 12 + 4 * (level - 1),
            Class::Priest => 10 + 3 * (level - 1),
        }
    }
    pub fn abilities(self) -> [Ability; 3] {
        match self {
            Class::Warrior => [ABILITIES[0], ABILITIES[1], ABILITIES[2]],
            Class::Mage => [ABILITIES[3], ABILITIES[4], ABILITIES[5]],
            Class::Priest => [ABILITIES[6], ABILITIES[7], ABILITIES[8]],
        }
    }
    pub fn weapon_name(self, tier: u8) -> &'static str {
        let t = (tier.clamp(1, 3) - 1) as usize;
        match self {
            Class::Warrior => ["Kurzschwert", "Stahlklinge", "Runenklinge"][t],
            Class::Mage => ["Lehrlingsstab", "Eichenstab", "Sternenstab"][t],
            Class::Priest => ["Holzkeule", "Segenskeule", "Lichtbringer"][t],
        }
    }
}

pub fn armor_name(tier: u8) -> &'static str {
    ["Lederwams", "Kettenhemd", "Ehrenrüstung"][(tier.clamp(1, 3) - 1) as usize]
}
pub fn weapon_bonus(tier: u8) -> i32 {
    [0, 5, 12][(tier.clamp(1, 3) - 1) as usize]
}
pub fn armor_bonus(tier: u8) -> i32 {
    [0, 30, 70][(tier.clamp(1, 3) - 1) as usize]
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Effect {
    /// Nahkampf (Reichweite in Pixeln)
    Melee,
    /// Geschoss auf das Ziel
    Bolt,
    /// Flaechenschaden um den Spieler
    Area,
    /// Selbstheilung
    Heal,
}

#[derive(Clone, Copy)]
pub struct Ability {
    pub name: &'static str,
    pub icon: usize,
    pub effect: Effect,
    /// Schaden/Heilung in Prozent des Angriffswerts
    pub power: i32,
    pub cost: i32,
    /// Abklingzeit in Frames
    pub cooldown: u16,
    /// Wut, die der Angriff erzeugt
    pub rage_gain: i32,
    /// Verlangsamt (1) oder wurzelt (2) das Ziel
    pub slow: u8,
    /// Geschossgrafik (0 Frost, 1 Feuer, 2 Licht)
    pub bolt: u8,
}

pub const ABILITIES: [Ability; 9] = [
    Ability { name: "Hieb", icon: 0, effect: Effect::Melee, power: 100, cost: 0, cooldown: 45, rage_gain: 14, slow: 0, bolt: 0 },
    Ability { name: "Heldenstoß", icon: 1, effect: Effect::Melee, power: 230, cost: 30, cooldown: 90, rage_gain: 0, slow: 0, bolt: 0 },
    Ability { name: "Wirbelwind", icon: 2, effect: Effect::Area, power: 140, cost: 25, cooldown: 360, rage_gain: 0, slow: 0, bolt: 0 },
    Ability { name: "Frostblitz", icon: 3, effect: Effect::Bolt, power: 100, cost: 6, cooldown: 55, rage_gain: 0, slow: 1, bolt: 0 },
    Ability { name: "Feuerball", icon: 4, effect: Effect::Bolt, power: 210, cost: 18, cooldown: 100, rage_gain: 0, slow: 0, bolt: 1 },
    Ability { name: "Frostnova", icon: 5, effect: Effect::Area, power: 80, cost: 20, cooldown: 600, rage_gain: 0, slow: 2, bolt: 0 },
    Ability { name: "Heiliger Schlag", icon: 6, effect: Effect::Bolt, power: 105, cost: 5, cooldown: 55, rage_gain: 0, slow: 0, bolt: 2 },
    Ability { name: "Heilung", icon: 7, effect: Effect::Heal, power: 35, cost: 25, cooldown: 150, rage_gain: 0, slow: 0, bolt: 0 },
    Ability { name: "Lichtwelle", icon: 8, effect: Effect::Area, power: 125, cost: 25, cooldown: 480, rage_gain: 0, slow: 0, bolt: 0 },
];

pub const MELEE_RANGE: i32 = 26;
pub const BOLT_RANGE: i32 = 120;
pub const AREA_RANGE: i32 = 48;
pub const GLOBAL_COOLDOWN: u16 = 30;

// ------------------------------------------------------------------ Gegner
pub const MOB_WOLF: u8 = 0;
pub const MOB_BOAR: u8 = 1;
pub const MOB_SPIDER: u8 = 2;
pub const MOB_KOBOLD: u8 = 3;
pub const MOB_BOSS: u8 = 4;
pub const MOB_LURKER: u8 = 5;

pub struct MobKind {
    pub name: &'static str,
    pub level: i32,
    pub hp: i32,
    pub dmg: i32,
    /// Geschwindigkeit in 1/16 Pixel pro Frame
    pub speed: i32,
    /// 0 = neutral (greift nur an, wenn angegriffen)
    pub aggro: i32,
    pub xp: i32,
    pub attack_delay: u16,
    pub respawn: u16,
}

pub const MOBS: [MobKind; 6] = [
    MobKind { name: "Grauwolf", level: 2, hp: 48, dmg: 6, speed: 14, aggro: 56, xp: 30, attack_delay: 70, respawn: 1500 },
    MobKind { name: "Wildeber", level: 1, hp: 40, dmg: 5, speed: 12, aggro: 0, xp: 22, attack_delay: 80, respawn: 1500 },
    MobKind { name: "Moorspinne", level: 4, hp: 75, dmg: 10, speed: 13, aggro: 60, xp: 48, attack_delay: 70, respawn: 1600 },
    MobKind { name: "Grubenkobold", level: 6, hp: 115, dmg: 14, speed: 13, aggro: 60, xp: 72, attack_delay: 75, respawn: 1600 },
    MobKind { name: "Krogg", level: 8, hp: 950, dmg: 24, speed: 10, aggro: 90, xp: 600, attack_delay: 80, respawn: 9000 },
    MobKind { name: "Moorschleicher", level: 5, hp: 100, dmg: 12, speed: 8, aggro: 52, xp: 62, attack_delay: 85, respawn: 1600 },
];

pub const MAX_LEVEL: i32 = 10;
pub fn xp_needed(level: i32) -> i32 {
    60 + 55 * level
}

// ------------------------------------------------------------------ Gegenstaende
pub const ITEM_TUSK: u8 = 0;
pub const ITEM_LILY: u8 = 1;
pub const ITEM_CANDLE: u8 = 2;
pub const ITEM_NAMES: [&str; 3] = ["Eberhauer", "Moorlilie", "Koboldkerze"];

// ------------------------------------------------------------------ Quests
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Goal {
    Kill(u8),
    Collect(u8),
    FindScout,
}

pub struct Quest {
    pub giver: u8,
    pub title: &'static str,
    pub intro: &'static str,
    pub goal: Goal,
    pub count: u8,
    pub done_text: &'static str,
    pub xp: i32,
    pub gold: i32,
    /// Belohnung: 0 nichts, 1 Waffe hoch, 2 Ruestung hoch, 3 Traenke
    pub reward: u8,
    pub requires: Option<usize>,
    pub min_level: i32,
}

pub const NPC_BRANDT: u8 = 0;
pub const NPC_MIRA: u8 = 1;
pub const NPC_OLAF: u8 = 2;
pub const NPC_VILLAGER: u8 = 3;

pub const NPC_NAMES: [&str; 4] = ["Hauptmann Brandt", "Kräuterfrau Mira", "Händler Olaf", "Bürger"];

pub const QUESTS: [Quest; 8] = [
    Quest {
        giver: NPC_BRANDT,
        title: "Wölfe vor dem Tor",
        intro: "Gut, dass du da bist! Grauwölfe aus dem Grauwald reißen unsere Schafe. Erlege 6 von ihnen. Du findest sie östlich der Brücke.",
        goal: Goal::Kill(MOB_WOLF),
        count: 6,
        done_text: "Gute Arbeit! Die Herde ist sicher. Nimm diese Waffe, du wirst sie brauchen.",
        xp: 160,
        gold: 15,
        reward: 1,
        requires: None,
        min_level: 1,
    },
    Quest {
        giver: NPC_MIRA,
        title: "Eberhauer für Mira",
        intro: "Für meine Salben brauche ich Eberhauer. Die Wildeber am Waldrand haben welche. Bring mir 5 Stück!",
        goal: Goal::Collect(ITEM_TUSK),
        count: 5,
        done_text: "Wunderbar, die sind perfekt! Hier, ein paar Heiltränke für dich.",
        xp: 130,
        gold: 10,
        reward: 3,
        requires: None,
        min_level: 1,
    },
    Quest {
        giver: NPC_MIRA,
        title: "Lilien im Nebelmoor",
        intro: "Im Nebelmoor südöstlich wachsen weiße Moorlilien. Pflücke 4 davon für mich. Pass auf die Spinnen auf!",
        goal: Goal::Collect(ITEM_LILY),
        count: 4,
        done_text: "Sie duften herrlich! Mein Mann hat dir dieses Kettenhemd hinterlassen.",
        xp: 240,
        gold: 20,
        reward: 2,
        requires: Some(1),
        min_level: 2,
    },
    Quest {
        giver: NPC_BRANDT,
        title: "Spinnenplage",
        intro: "Moorspinnen breiten sich bis zur Südstraße aus. Töte 8 von ihnen, bevor sie das Dorf erreichen.",
        goal: Goal::Kill(MOB_SPIDER),
        count: 8,
        done_text: "Die Straße ist wieder sicher. Lindhain dankt dir!",
        xp: 280,
        gold: 25,
        reward: 0,
        requires: Some(0),
        min_level: 3,
    },
    Quest {
        giver: NPC_BRANDT,
        title: "Der vermisste Späher",
        intro: "Mein Späher Jorin kam nicht aus dem Moor zurück. Er wollte zur Südostecke. Finde ihn!",
        goal: Goal::FindScout,
        count: 1,
        done_text: "Jorin ist tot? Und auf seiner Karte ist die alte Mine markiert. Die Kobolde stecken dahinter!",
        xp: 220,
        gold: 15,
        reward: 0,
        requires: Some(3),
        min_level: 4,
    },
    Quest {
        giver: NPC_BRANDT,
        title: "Unruhe in der Mine",
        intro: "Die Grubenkobolde in der Mine nördlich des Waldes werden immer frecher. Töte 10 von ihnen!",
        goal: Goal::Kill(MOB_KOBOLD),
        count: 10,
        done_text: "Hervorragend! Diese Waffe hat einst meinem Vater gehört. Führe sie gut.",
        xp: 400,
        gold: 30,
        reward: 1,
        requires: Some(4),
        min_level: 5,
    },
    Quest {
        giver: NPC_MIRA,
        title: "Kerzenwachs",
        intro: "Die Kobolde tragen Kerzen auf dem Kopf. Ihr Wachs heilt Wunden! Bring mir 6 Koboldkerzen.",
        goal: Goal::Collect(ITEM_CANDLE),
        count: 6,
        done_text: "Danke! Daraus mache ich gleich neue Tränke für dich.",
        xp: 320,
        gold: 25,
        reward: 3,
        requires: Some(2),
        min_level: 5,
    },
    Quest {
        giver: NPC_BRANDT,
        title: "Der Grubenkönig",
        intro: "Ihr Anführer, Grubenkönig Krogg, haust im Osten der Mine. Er ist gefährlich, sei mindestens Stufe 7. Bring ihn zur Strecke!",
        goal: Goal::Kill(MOB_BOSS),
        count: 1,
        done_text: "Du hast Krogg besiegt! Ganz Lindhain feiert dich. Nimm die Ehrenrüstung, Held der Grenzlande!",
        xp: 800,
        gold: 100,
        reward: 2,
        requires: Some(5),
        min_level: 6,
    },
];

pub const QS_NONE: u8 = 0;
pub const QS_ACTIVE: u8 = 1;
pub const QS_READY: u8 = 2;
pub const QS_DONE: u8 = 3;

pub const POTION_PRICE: i32 = 8;
pub const WEAPON_PRICE: [i32; 3] = [0, 70, 160];
pub const ARMOR_PRICE: [i32; 3] = [0, 60, 150];

pub const VILLAGER_LINES: [&str; 4] = [
    "Seit die Kobolde aus der Mine kommen, traut sich niemand mehr nach Norden.",
    "Hast du schon den Brunnen gesehen? Das Wasser ist das beste der Grenzlande.",
    "Wenn du stirbst, erwachst du am Friedhof. Sagt jedenfalls der alte Priester.",
    "Händler Olaf verkauft Heiltränke. Teuer, aber sie retten Leben!",
];

pub const CHAT: [&str; 10] = [
    "[Welt] Elaria: Gruppe für die Mine gesucht!",
    "[Welt] Thorgrim: Verkaufe Eberhauer, billig!",
    "[Welt] Brakk: Wo finde ich Moorlilien?",
    "[Welt] Elaria: Krogg ist so schwer...",
    "[Welt] Fenna: Gilde <Lindwurm> sucht Mitglieder",
    "[Welt] Thorgrim: Wer duelliert sich?",
    "[Welt] Brakk: Endlich Stufe 5!",
    "[Welt] Fenna: Moorspinnen sind eklig.",
    "[Welt] Elaria: Danke für die Heilung!",
    "[Welt] Brakk: Wann kommt das nächste Update?",
];
