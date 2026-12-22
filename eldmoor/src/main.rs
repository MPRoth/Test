//! ELDMOOR - Chroniken der Grenzlande
//!
//! Ein kleines Fantasy-Rollenspiel mit MMO-Mechaniken (Klassen, Quests, Gegner mit
//! Respawn, Beute, Stufenaufstieg, Faehigkeiten mit Abklingzeit, Boss) fuer den
//! Game Boy Advance - spielbar auf dem Analog Pocket.
#![no_std]
#![no_main]

extern crate alloc;

mod data;
mod map_data;
mod ui;

use agb::{
    display::{
        GraphicsFrame, Priority,
        object::{Object, Sprite},
        tiled::{InfiniteScrolledMap, RegularBackground, RegularBackgroundSize, TileFormat},
    },
    include_aseprite, include_background_gfx,
    input::{Button, ButtonController},
    save::SaveSlotManager,
};
use alloc::format;
use alloc::string::String;
use alloc::vec::Vec;
use serde::{Deserialize, Serialize};

use data::*;
use map_data::*;

include_background_gfx!(mod bg, TILES => "gfx/tiles.png");

include_aseprite!(mod spr,
    "gfx/sprites/warrior_down.gif", "gfx/sprites/warrior_up.gif", "gfx/sprites/warrior_side.gif",
    "gfx/sprites/mage_down.gif", "gfx/sprites/mage_up.gif", "gfx/sprites/mage_side.gif",
    "gfx/sprites/priest_down.gif", "gfx/sprites/priest_up.gif", "gfx/sprites/priest_side.gif",
    "gfx/sprites/npc_guard.gif", "gfx/sprites/npc_herbalist.gif", "gfx/sprites/npc_merchant.gif",
    "gfx/sprites/npc_villager.gif",
    "gfx/sprites/wolf.gif", "gfx/sprites/boar.gif", "gfx/sprites/spider.gif", "gfx/sprites/kobold.gif",
    "gfx/sprites/boss.gif", "gfx/sprites/lurker.gif",
    "gfx/sprites/mark_quest.png", "gfx/sprites/mark_done.png", "gfx/sprites/target.png",
    "gfx/sprites/frostbolt.png", "gfx/sprites/fireball.png", "gfx/sprites/holybolt.png",
    "gfx/sprites/slash.png", "gfx/sprites/herb.png", "gfx/sprites/scout.png",
    "gfx/sprites/nova.gif", "gfx/sprites/whirl.gif", "gfx/sprites/lightwave.gif", "gfx/sprites/healfx.png",
    "gfx/sprites/digits_y.gif", "gfx/sprites/digits_r.gif", "gfx/sprites/digits_g.gif",
);

const SAVE_MAGIC: [u8; 32] = *b"eldmoor-save-v1_________________";
const SUB: i32 = 16; // Unterpixel je Pixel

// ------------------------------------------------------------------ Hilfen
fn rnd(n: i32) -> i32 {
    (agb::rng::next_i32() as u32 % n.max(1) as u32) as i32
}

fn dist2(ax: i32, ay: i32, bx: i32, by: i32) -> i32 {
    let dx = (ax - bx) / SUB;
    let dy = (ay - by) / SUB;
    dx * dx + dy * dy
}

fn in_range(ax: i32, ay: i32, bx: i32, by: i32, r: i32) -> bool {
    dist2(ax, ay, bx, by) <= r * r
}

fn meta_at(px: i32, py: i32) -> u8 {
    let mx = px.div_euclid(16);
    let my = py.div_euclid(16);
    if mx < 0 || my < 0 || mx >= MAP_W || my >= MAP_H {
        return T_TREE;
    }
    MAP[(my * MAP_W + mx) as usize]
}

fn solid_at(px: i32, py: i32) -> bool {
    SOLID[meta_at(px, py) as usize]
}

/// Fusskasten (10x5 Pixel) am Punkt (x, y) in Unterpixeln
fn blocked(x: i32, y: i32) -> bool {
    let px = x / SUB;
    let py = y / SUB;
    solid_at(px - 5, py + 3) || solid_at(px + 4, py + 3) || solid_at(px - 5, py + 7) || solid_at(px + 4, py + 7)
}

// ------------------------------------------------------------------ Spielobjekte
#[derive(Clone, Copy, PartialEq, Eq)]
enum MobState {
    Idle,
    Chase,
    Return,
}

struct Mob {
    kind: u8,
    home_x: i32,
    home_y: i32,
    x: i32,
    y: i32,
    hp: i32,
    alive: bool,
    respawn: u16,
    state: MobState,
    atk_timer: u16,
    wander_x: i32,
    wander_y: i32,
    wander_timer: u16,
    slow: u16,
    root: u16,
    flip: bool,
    anim: u16,
    flash: u8,
    slam: u16,
}

impl Mob {
    fn new(kind: u8, x: i32, y: i32) -> Mob {
        Mob {
            kind,
            home_x: x * SUB,
            home_y: y * SUB,
            x: x * SUB,
            y: y * SUB,
            hp: MOBS[kind as usize].hp,
            alive: true,
            respawn: 0,
            state: MobState::Idle,
            atk_timer: 0,
            wander_x: x * SUB,
            wander_y: y * SUB,
            wander_timer: rnd(200) as u16,
            slow: 0,
            root: 0,
            flip: false,
            anim: 0,
            flash: 0,
            slam: 400,
        }
    }
    fn def(&self) -> &'static MobKind {
        &MOBS[self.kind as usize]
    }
}

struct Bolt {
    x: i32,
    y: i32,
    target: usize,
    dmg: i32,
    slow: u8,
    kind: u8,
}

struct Float {
    x: i32,
    y: i32,
    value: i32,
    color: u8, // 0 gelb, 1 rot, 2 gruen
    timer: u16,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum FxKind {
    Slash,
    Nova,
    Whirl,
    Light,
    Heal,
    Slam,
}

struct Fx {
    kind: FxKind,
    x: i32,
    y: i32,
    timer: u16,
    flip: bool,
}

#[allow(dead_code)]
struct Wanderer {
    name: &'static str,
    class: Class,
    x: i32,
    y: i32,
    tx: i32,
    ty: i32,
    timer: u16,
    anim: u16,
    dir: u8,
    flip: bool,
}

struct Player {
    class: Class,
    level: i32,
    xp: i32,
    gold: i32,
    hp: i32,
    res: i32,
    x: i32,
    y: i32,
    dir: u8, // 0 runter, 1 hoch, 2 seitlich
    flip: bool,
    anim: u16,
    moving: bool,
    cds: [u16; 3],
    gcd: u16,
    weapon: u8,
    armor: u8,
    potions: i32,
    items: [i32; 3],
    target: Option<usize>,
    regen: u16,
    combat: u16,
    potion_cd: u16,
}

impl Player {
    fn new(class: Class) -> Player {
        let mut p = Player {
            class,
            level: 1,
            xp: 0,
            gold: 5,
            hp: 0,
            res: 0,
            x: START.0 * SUB,
            y: START.1 * SUB,
            dir: 0,
            flip: false,
            anim: 0,
            moving: false,
            cds: [0; 3],
            gcd: 0,
            weapon: 1,
            armor: 1,
            potions: 2,
            items: [0; 3],
            target: None,
            regen: 0,
            combat: 0,
            potion_cd: 0,
        };
        p.hp = p.max_hp();
        p.res = if class.uses_rage() { 0 } else { p.max_res() };
        p
    }
    fn max_hp(&self) -> i32 {
        self.class.base_hp(self.level) + armor_bonus(self.armor)
    }
    fn max_res(&self) -> i32 {
        self.class.base_res(self.level)
    }
    fn atk(&self) -> i32 {
        self.class.base_atk(self.level) + weapon_bonus(self.weapon)
    }
    fn px(&self) -> i32 {
        self.x / SUB
    }
    fn py(&self) -> i32 {
        self.y / SUB
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct SaveData {
    class: u8,
    level: i32,
    xp: i32,
    gold: i32,
    hp: i32,
    res: i32,
    x: i32,
    y: i32,
    weapon: u8,
    armor: u8,
    potions: i32,
    items: [i32; 3],
    quest_state: [u8; 8],
    quest_prog: [u8; 8],
}

// ------------------------------------------------------------------ Dialoge
#[derive(Clone, Copy, PartialEq, Eq)]
enum DialogAction {
    None,
    Offer(usize),
    TurnIn(usize),
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Mode {
    Title,
    ClassSelect,
    Play,
    Dialog,
    Shop,
    Menu,
    Dead,
}

struct Game {
    mode: Mode,
    player: Player,
    mobs: Vec<Mob>,
    bolts: Vec<Bolt>,
    floats: Vec<Float>,
    fx: Vec<Fx>,
    wanderers: Vec<Wanderer>,
    herbs: [u16; HERBS.len()],
    quest_state: [u8; 8],
    quest_prog: [u8; 8],
    msg: String,
    msg_timer: u16,
    chat_timer: u16,
    chat_idx: usize,
    frame: u32,
    // Dialog
    dlg_speaker: &'static str,
    dlg_lines: Vec<String>,
    dlg_page: usize,
    dlg_action: DialogAction,
    // Auswahl in Menues
    sel: i32,
    menu_page: i32,
    hud_dirty: bool,
    has_save: bool,
    villager_line: usize,
}

impl Game {
    fn new() -> Game {
        let mut mobs = Vec::new();
        for &(k, x, y) in MOB_SPAWNS.iter() {
            mobs.push(Mob::new(k, x, y));
        }
        let wanderers = [
            ("Elaria", Class::Mage, 40, 26),
            ("Thorgrim", Class::Warrior, 20, 33),
            ("Brakk", Class::Warrior, 50, 46),
            ("Fenna", Class::Priest, 14, 29),
        ]
        .iter()
        .map(|&(name, class, x, y)| Wanderer {
            name,
            class,
            x: x * 16 * SUB,
            y: y * 16 * SUB,
            tx: x * 16 * SUB,
            ty: y * 16 * SUB,
            timer: 0,
            anim: 0,
            dir: 0,
            flip: false,
        })
        .collect();
        Game {
            mode: Mode::Title,
            player: Player::new(Class::Warrior),
            mobs,
            bolts: Vec::new(),
            floats: Vec::new(),
            fx: Vec::new(),
            wanderers,
            herbs: [0; HERBS.len()],
            quest_state: [QS_NONE; 8],
            quest_prog: [0; 8],
            msg: String::new(),
            msg_timer: 0,
            chat_timer: 900,
            chat_idx: 0,
            frame: 0,
            dlg_speaker: "",
            dlg_lines: Vec::new(),
            dlg_page: 0,
            dlg_action: DialogAction::None,
            sel: 0,
            menu_page: 0,
            hud_dirty: true,
            has_save: false,
            villager_line: 0,
        }
    }

    fn message(&mut self, s: String) {
        self.msg = s;
        self.msg_timer = 180;
        self.hud_dirty = true;
    }

    // -------------------------------------------------------------- Speichern
    fn save_data(&self) -> SaveData {
        let p = &self.player;
        SaveData {
            class: p.class.to_u8(),
            level: p.level,
            xp: p.xp,
            gold: p.gold,
            hp: p.hp,
            res: p.res,
            x: p.x,
            y: p.y,
            weapon: p.weapon,
            armor: p.armor,
            potions: p.potions,
            items: p.items,
            quest_state: self.quest_state,
            quest_prog: self.quest_prog,
        }
    }

    fn load_data(&mut self, d: &SaveData) {
        let mut p = Player::new(Class::from_u8(d.class));
        p.level = d.level.clamp(1, MAX_LEVEL);
        p.xp = d.xp;
        p.gold = d.gold;
        p.x = d.x;
        p.y = d.y;
        p.weapon = d.weapon;
        p.armor = d.armor;
        p.potions = d.potions;
        p.items = d.items;
        p.hp = d.hp.clamp(1, p.max_hp());
        p.res = d.res.clamp(0, p.max_res());
        if blocked(p.x, p.y) {
            p.x = START.0 * SUB;
            p.y = START.1 * SUB;
        }
        self.player = p;
        self.quest_state = d.quest_state;
        self.quest_prog = d.quest_prog;
    }

    // -------------------------------------------------------------- Quests
    fn quest_available(&self, q: usize) -> bool {
        let qd = &QUESTS[q];
        self.quest_state[q] == QS_NONE
            && qd.requires.map_or(true, |r| self.quest_state[r] == QS_DONE)
            && self.player.level >= qd.min_level
    }

    fn npc_marker(&self, npc: u8) -> u8 {
        // 2 = Quest abgeben, 1 = Quest verfuegbar
        let mut m = 0;
        for (q, qd) in QUESTS.iter().enumerate() {
            if qd.giver != npc {
                continue;
            }
            if self.quest_state[q] == QS_READY {
                return 2;
            }
            if self.quest_available(q) {
                m = 1;
            }
        }
        m
    }

    fn progress(&mut self, goal: Goal, amount: u8) {
        for (q, qd) in QUESTS.iter().enumerate() {
            if self.quest_state[q] == QS_ACTIVE && qd.goal == goal {
                self.quest_prog[q] = (self.quest_prog[q] + amount).min(qd.count);
                let txt = format!("{}: {}/{}", short_goal(goal), self.quest_prog[q], qd.count);
                if self.quest_prog[q] >= qd.count {
                    self.quest_state[q] = QS_READY;
                    self.message(format!("{} (fertig!)", txt));
                } else {
                    self.message(txt);
                }
            }
        }
    }

    fn quest_wants(&self, goal: Goal) -> bool {
        QUESTS
            .iter()
            .enumerate()
            .any(|(q, qd)| self.quest_state[q] == QS_ACTIVE && qd.goal == goal)
    }

    fn open_dialog(&mut self, speaker: &'static str, text: &str, action: DialogAction) {
        self.dlg_speaker = speaker;
        self.dlg_lines = ui::wrap(text, 28);
        self.dlg_page = 0;
        self.dlg_action = action;
        self.mode = Mode::Dialog;
        self.hud_dirty = true;
    }

    fn talk(&mut self, npc: u8) {
        let name = NPC_NAMES[npc as usize];
        if npc == NPC_OLAF {
            self.sel = 0;
            self.mode = Mode::Shop;
            self.hud_dirty = true;
            return;
        }
        if npc == NPC_VILLAGER {
            let line = VILLAGER_LINES[self.villager_line % VILLAGER_LINES.len()];
            self.villager_line += 1;
            self.open_dialog(name, line, DialogAction::None);
            return;
        }
        // fertige Quest abgeben?
        for (q, qd) in QUESTS.iter().enumerate() {
            if qd.giver == npc && self.quest_state[q] == QS_READY {
                self.open_dialog(name, qd.done_text, DialogAction::TurnIn(q));
                return;
            }
        }
        for (q, qd) in QUESTS.iter().enumerate() {
            if qd.giver == npc && self.quest_available(q) {
                let t = format!("[{}] {}", qd.title, qd.intro);
                self.open_dialog(name, &t, DialogAction::Offer(q));
                return;
            }
        }
        // aktive Quest erinnern
        for (q, qd) in QUESTS.iter().enumerate() {
            if qd.giver == npc && self.quest_state[q] == QS_ACTIVE {
                let t = format!("Wie läuft es mit \"{}\"? ({}/{})", qd.title, self.quest_prog[q], qd.count);
                self.open_dialog(name, &t, DialogAction::None);
                return;
            }
        }
        let t = if self.quest_state[7] == QS_DONE {
            "Die Grenzlande sind sicher - dank dir, Held!"
        } else if npc == NPC_BRANDT {
            "Werde stärker und komm dann wieder. Ich habe bald neue Aufgaben für dich."
        } else {
            "Komm später wieder, vielleicht brauche ich dann deine Hilfe."
        };
        self.open_dialog(name, t, DialogAction::None);
    }

    fn accept_quest(&mut self, q: usize) {
        self.quest_state[q] = QS_ACTIVE;
        self.quest_prog[q] = 0;
        // bereits gesammelte Gegenstaende zaehlen
        if let Goal::Collect(item) = QUESTS[q].goal {
            let have = self.player.items[item as usize].min(QUESTS[q].count as i32);
            if have > 0 {
                self.quest_prog[q] = have as u8;
                if self.quest_prog[q] >= QUESTS[q].count {
                    self.quest_state[q] = QS_READY;
                }
            }
        }
        self.message(format!("Quest angenommen: {}", QUESTS[q].title));
    }

    fn turn_in(&mut self, q: usize) {
        let qd = &QUESTS[q];
        self.quest_state[q] = QS_DONE;
        if let Goal::Collect(item) = qd.goal {
            self.player.items[item as usize] = (self.player.items[item as usize] - qd.count as i32).max(0);
        }
        self.player.gold += qd.gold;
        let reward = match qd.reward {
            1 => {
                self.player.weapon = (self.player.weapon + 1).min(3);
                format!(" + {}", self.player.class.weapon_name(self.player.weapon))
            }
            2 => {
                self.player.armor = (self.player.armor + 1).min(3);
                let p = &mut self.player;
                p.hp = p.max_hp();
                format!(" + {}", armor_name(self.player.armor))
            }
            3 => {
                self.player.potions += 3;
                String::from(" + 3 Heiltränke")
            }
            _ => String::new(),
        };
        self.message(format!("Quest abgeschlossen! +{}g{}", qd.gold, reward));
        self.gain_xp(qd.xp);
    }

    fn gain_xp(&mut self, xp: i32) {
        let p = &mut self.player;
        if p.level >= MAX_LEVEL {
            return;
        }
        p.xp += xp;
        let mut leveled = false;
        while p.level < MAX_LEVEL && p.xp >= xp_needed(p.level) {
            p.xp -= xp_needed(p.level);
            p.level += 1;
            leveled = true;
        }
        if p.level >= MAX_LEVEL {
            p.xp = 0;
        }
        if leveled {
            p.hp = p.max_hp();
            if !p.class.uses_rage() {
                p.res = p.max_res();
            }
            let lvl = p.level;
            self.fx.push(Fx { kind: FxKind::Light, x: p.x, y: p.y, timer: 40, flip: false });
            self.message(format!("Stufe {} erreicht! Du fühlst dich stärker.", lvl));
            jingle();
        }
        self.hud_dirty = true;
    }

    // -------------------------------------------------------------- Kampf
    fn hostile_targets(&self, range: i32) -> Vec<usize> {
        let p = &self.player;
        let mut v: Vec<(i32, usize)> = self
            .mobs
            .iter()
            .enumerate()
            .filter(|(_, m)| m.alive && in_range(m.x, m.y, p.x, p.y, range))
            .map(|(i, m)| (dist2(m.x, m.y, p.x, p.y), i))
            .collect();
        v.sort_by_key(|e| e.0);
        v.into_iter().map(|e| e.1).collect()
    }

    fn valid_target(&self) -> Option<usize> {
        self.player.target.filter(|&t| {
            let m = &self.mobs[t];
            m.alive && in_range(m.x, m.y, self.player.x, self.player.y, 160)
        })
    }

    fn cycle_target(&mut self) {
        let list = self.hostile_targets(130);
        if list.is_empty() {
            self.player.target = None;
        } else {
            let next = match self.player.target.and_then(|t| list.iter().position(|&i| i == t)) {
                Some(pos) => list[(pos + 1) % list.len()],
                None => list[0],
            };
            self.player.target = Some(next);
        }
        self.hud_dirty = true;
    }

    fn damage_mob(&mut self, idx: usize, dmg: i32, slow: u8) {
        let m = &mut self.mobs[idx];
        if !m.alive {
            return;
        }
        let dmg = (dmg + rnd(dmg / 5 + 1) - dmg / 10).max(1);
        m.hp -= dmg;
        m.flash = 6;
        if m.state != MobState::Return {
            m.state = MobState::Chase;
        }
        if slow == 1 {
            m.slow = 180;
        } else if slow == 2 {
            m.root = 180;
        }
        let (x, y) = (m.x, m.y);
        self.floats.push(Float { x: x / SUB, y: y / SUB - 12, value: dmg, color: 0, timer: 40 });
        self.player.combat = 300;
        if self.mobs[idx].hp <= 0 {
            self.kill_mob(idx);
        }
        self.hud_dirty = true;
    }

    fn kill_mob(&mut self, idx: usize) {
        let kind = self.mobs[idx].kind;
        {
            let m = &mut self.mobs[idx];
            m.alive = false;
            m.respawn = m.def().respawn;
            m.hp = 0;
        }
        if self.player.target == Some(idx) {
            self.player.target = None;
        }
        let def = &MOBS[kind as usize];
        // Erfahrung (weniger bei viel niedrigeren Gegnern)
        let diff = self.player.level - def.level;
        let xp = if diff >= 4 { def.xp / 5 } else if diff >= 2 { def.xp / 2 } else { def.xp };
        let gold = def.level * 2 + rnd(def.level * 2 + 2);
        self.player.gold += gold;
        let mut loot = format!("{} besiegt: +{} EP, +{}g", def.name, xp, gold);
        if kind == MOB_BOAR && self.quest_wants(Goal::Collect(ITEM_TUSK)) && rnd(100) < 65 {
            self.player.items[ITEM_TUSK as usize] += 1;
            loot = format!("Beute: {}", ITEM_NAMES[ITEM_TUSK as usize]);
            self.message(loot.clone());
            self.progress(Goal::Collect(ITEM_TUSK), 1);
        } else if kind == MOB_KOBOLD && self.quest_wants(Goal::Collect(ITEM_CANDLE)) && rnd(100) < 55 {
            self.player.items[ITEM_CANDLE as usize] += 1;
            self.progress(Goal::Collect(ITEM_CANDLE), 1);
        } else if rnd(100) < 8 {
            self.player.potions += 1;
            loot = String::from("Beute: Heiltrank!");
            self.message(loot.clone());
        } else {
            self.message(loot.clone());
        }
        self.progress(Goal::Kill(kind), 1);
        self.gain_xp(xp);
    }

    fn damage_player(&mut self, dmg: i32) {
        let p = &mut self.player;
        let dmg = (dmg + rnd(dmg / 4 + 1) - dmg / 8).max(1);
        p.hp -= dmg;
        p.combat = 300;
        if p.class.uses_rage() {
            p.res = (p.res + 6).min(p.max_res());
        }
        self.floats.push(Float { x: p.x / SUB, y: p.y / SUB - 14, value: dmg, color: 1, timer: 40 });
        snd_hit();
        if p.hp <= 0 {
            p.hp = 0;
            self.mode = Mode::Dead;
            for m in self.mobs.iter_mut() {
                if m.state == MobState::Chase {
                    m.state = MobState::Return;
                }
            }
        }
        self.hud_dirty = true;
    }

    fn use_ability(&mut self, slot: usize) {
        let ab = self.player.class.abilities()[slot];
        if self.player.cds[slot] > 0 || self.player.gcd > 0 {
            return;
        }
        if self.player.res < ab.cost {
            self.message(String::from(if self.player.class.uses_rage() {
                "Nicht genug Wut."
            } else {
                "Nicht genug Mana."
            }));
            return;
        }
        let atk = self.player.atk();
        match ab.effect {
            Effect::Melee | Effect::Bolt => {
                let range = if ab.effect == Effect::Melee { MELEE_RANGE } else { BOLT_RANGE };
                let mut target = self.valid_target();
                if target.is_none() {
                    target = self.hostile_targets(range + 20).first().copied();
                    self.player.target = target;
                }
                let Some(t) = target else {
                    self.message(String::from("Kein Ziel in der Nähe."));
                    return;
                };
                let (mx, my) = (self.mobs[t].x, self.mobs[t].y);
                if !in_range(mx, my, self.player.x, self.player.y, range) {
                    self.message(String::from("Zu weit entfernt."));
                    return;
                }
                self.face(mx, my);
                let dmg = atk * ab.power / 100;
                if ab.effect == Effect::Melee {
                    self.fx.push(Fx { kind: FxKind::Slash, x: mx, y: my, timer: 12, flip: mx < self.player.x });
                    self.damage_mob(t, dmg, ab.slow);
                    snd_swing();
                } else {
                    self.bolts.push(Bolt { x: self.player.x, y: self.player.y - 6 * SUB, target: t, dmg, slow: ab.slow, kind: ab.bolt });
                    snd_cast();
                }
            }
            Effect::Area => {
                let kind = match ab.icon {
                    2 => FxKind::Whirl,
                    5 => FxKind::Nova,
                    _ => FxKind::Light,
                };
                self.fx.push(Fx { kind, x: self.player.x, y: self.player.y, timer: 24, flip: false });
                let dmg = atk * ab.power / 100;
                for i in self.hostile_targets(AREA_RANGE) {
                    self.damage_mob(i, dmg, ab.slow);
                }
                if ab.icon == 8 {
                    let heal = self.player.max_hp() / 10;
                    self.heal_player(heal);
                }
                snd_cast();
            }
            Effect::Heal => {
                let heal = self.player.max_hp() * ab.power / 100 + atk;
                self.heal_player(heal);
                self.fx.push(Fx { kind: FxKind::Heal, x: self.player.x, y: self.player.y, timer: 30, flip: false });
                snd_cast();
            }
        }
        let p = &mut self.player;
        p.res -= ab.cost;
        p.res = (p.res + ab.rage_gain).min(p.max_res());
        p.cds[slot] = ab.cooldown;
        p.gcd = GLOBAL_COOLDOWN;
        p.combat = 300;
        self.hud_dirty = true;
    }

    fn heal_player(&mut self, amount: i32) {
        let p = &mut self.player;
        let max = p.max_hp();
        let real = amount.min(max - p.hp);
        p.hp += real;
        if real > 0 {
            self.floats.push(Float { x: p.x / SUB, y: p.y / SUB - 14, value: real, color: 2, timer: 40 });
        }
        self.hud_dirty = true;
    }

    fn drink_potion(&mut self) {
        if self.player.potions <= 0 {
            self.message(String::from("Keine Heiltränke mehr."));
            return;
        }
        if self.player.potion_cd > 0 {
            return;
        }
        self.player.potions -= 1;
        self.player.potion_cd = 300;
        let h = self.player.max_hp() / 2;
        self.heal_player(h);
        self.fx.push(Fx { kind: FxKind::Heal, x: self.player.x, y: self.player.y, timer: 30, flip: false });
        snd_cast();
    }

    fn face(&mut self, tx: i32, ty: i32) {
        let dx = tx - self.player.x;
        let dy = ty - self.player.y;
        if dx.abs() > dy.abs() {
            self.player.dir = 2;
            self.player.flip = dx < 0;
        } else {
            self.player.dir = if dy < 0 { 1 } else { 0 };
        }
    }

    // -------------------------------------------------------------- Interaktion
    fn interact(&mut self) -> bool {
        let (px, py) = (self.player.x, self.player.y);
        for (i, &(kind, x, y)) in NPCS.iter().enumerate() {
            let _ = i;
            if in_range(x * SUB, y * SUB, px, py, 24) {
                self.talk(kind);
                return true;
            }
        }
        if self.quest_wants(Goal::Collect(ITEM_LILY)) {
            for (i, &(x, y)) in HERBS.iter().enumerate() {
                if self.herbs[i] == 0 && in_range(x * SUB, y * SUB, px, py, 20) {
                    self.herbs[i] = 3600;
                    self.player.items[ITEM_LILY as usize] += 1;
                    self.progress(Goal::Collect(ITEM_LILY), 1);
                    snd_cast();
                    return true;
                }
            }
        }
        if in_range(SCOUT.0 * SUB, SCOUT.1 * SUB, px, py, 22) {
            if self.quest_wants(Goal::FindScout) {
                self.open_dialog("Späher Jorin", "Jorin liegt leblos im Schilf. In seiner Hand: eine Karte mit einem roten Kreuz über der alten Mine. Kehre zu Brandt zurück.", DialogAction::None);
                self.progress(Goal::FindScout, 1);
            } else {
                self.open_dialog("", "Ein lebloser Körper liegt im Schilf...", DialogAction::None);
            }
            return true;
        }
        false
    }

    // -------------------------------------------------------------- Aktualisierung
    fn update_play(&mut self, input: &ButtonController) {
        self.frame = self.frame.wrapping_add(1);
        // Eingaben
        if input.is_just_pressed(Button::Start) {
            self.mode = Mode::Menu;
            self.menu_page = 0;
            self.hud_dirty = true;
            return;
        }
        if input.is_just_pressed(Button::L) {
            self.cycle_target();
        }
        if input.is_just_pressed(Button::Select) {
            self.drink_potion();
        }
        if input.is_just_pressed(Button::A) && !self.interact() {
            self.use_ability(0);
        }
        if self.mode != Mode::Play {
            return;
        }
        if input.is_just_pressed(Button::B) {
            self.use_ability(1);
        }
        if input.is_just_pressed(Button::R) {
            self.use_ability(2);
        }

        // Bewegung
        let dx = input.x_tri() as i32;
        let dy = input.y_tri() as i32;
        let p = &mut self.player;
        p.moving = dx != 0 || dy != 0;
        if p.moving {
            let speed = if dx != 0 && dy != 0 { 15 } else { 21 };
            let nx = p.x + dx * speed;
            if !blocked(nx, p.y) {
                p.x = nx;
            }
            let ny = p.y + dy * speed;
            if !blocked(p.x, ny) {
                p.y = ny;
            }
            if dy != 0 && dx == 0 {
                p.dir = if dy < 0 { 1 } else { 0 };
            } else if dx != 0 {
                p.dir = 2;
                p.flip = dx < 0;
            }
            p.anim = p.anim.wrapping_add(1);
        }

        // Abklingzeiten, Regeneration
        for cd in p.cds.iter_mut() {
            if *cd > 0 {
                *cd -= 1;
                if *cd % 30 == 0 {
                    self.hud_dirty = true;
                }
            }
        }
        if p.gcd > 0 {
            p.gcd -= 1;
            if p.gcd == 0 {
                self.hud_dirty = true;
            }
        }
        if p.potion_cd > 0 {
            p.potion_cd -= 1;
        }
        if p.combat > 0 {
            p.combat -= 1;
        }
        p.regen += 1;
        if p.regen >= 30 {
            p.regen = 0;
            let maxhp = p.max_hp();
            let maxres = p.max_res();
            let hp_gain = if p.combat > 0 { maxhp / 100 } else { maxhp / 20 };
            p.hp = (p.hp + hp_gain.max(1)).min(maxhp);
            if p.class.uses_rage() {
                if p.combat == 0 {
                    p.res = (p.res - 3).max(0);
                }
            } else {
                let g = if p.combat > 0 { maxres / 40 } else { maxres / 12 };
                p.res = (p.res + g.max(1)).min(maxres);
            }
            self.hud_dirty = true;
        }

        self.update_mobs();
        self.update_bolts();
        self.update_world();
    }

    fn update_mobs(&mut self) {
        let (px, py) = (self.player.x, self.player.y);
        let mut hits: Vec<i32> = Vec::new();
        let mut slam_fx: Vec<(i32, i32)> = Vec::new();
        for m in self.mobs.iter_mut() {
            if !m.alive {
                if m.respawn > 0 {
                    m.respawn -= 1;
                } else {
                    *m = Mob::new(m.kind, m.home_x / SUB, m.home_y / SUB);
                }
                continue;
            }
            if m.flash > 0 {
                m.flash -= 1;
            }
            if m.slow > 0 {
                m.slow -= 1;
            }
            if m.root > 0 {
                m.root -= 1;
            }
            let def = &MOBS[m.kind as usize];
            let dist_home = dist2(m.x, m.y, m.home_x, m.home_y);
            match m.state {
                MobState::Idle => {
                    if def.aggro > 0 && in_range(m.x, m.y, px, py, def.aggro) {
                        m.state = MobState::Chase;
                    }
                    if m.wander_timer > 0 {
                        m.wander_timer -= 1;
                    } else {
                        m.wander_timer = 120 + rnd(240) as u16;
                        m.wander_x = m.home_x + (rnd(64) - 32) * SUB;
                        m.wander_y = m.home_y + (rnd(64) - 32) * SUB;
                    }
                    step_towards(m, m.wander_x, m.wander_y, def.speed / 2);
                }
                MobState::Chase => {
                    if dist_home > 170 * 170 {
                        m.state = MobState::Return;
                    } else if in_range(m.x, m.y, px, py, if m.kind == MOB_BOSS { 20 } else { 14 }) {
                        if m.atk_timer > 0 {
                            m.atk_timer -= 1;
                        } else {
                            m.atk_timer = def.attack_delay;
                            hits.push(def.dmg);
                        }
                        m.flip = px < m.x;
                    } else {
                        if m.atk_timer > 20 {
                            m.atk_timer -= 1;
                        }
                        let sp = if m.slow > 0 { def.speed / 2 } else { def.speed };
                        if m.root == 0 {
                            step_towards(m, px, py, sp);
                        }
                    }
                    // Boss: Bodenstampfer
                    if m.kind == MOB_BOSS {
                        if m.slam > 0 {
                            m.slam -= 1;
                            if m.slam == 60 {
                                slam_fx.push((m.x, m.y));
                            }
                        } else {
                            m.slam = 420;
                            if in_range(m.x, m.y, px, py, 44) {
                                hits.push(def.dmg + def.dmg / 2);
                            }
                        }
                    }
                }
                MobState::Return => {
                    step_towards(m, m.home_x, m.home_y, def.speed * 2);
                    m.hp = def.hp;
                    if dist_home < 9 {
                        m.state = MobState::Idle;
                    }
                }
            }
            m.anim = m.anim.wrapping_add(1);
        }
        for (x, y) in slam_fx {
            self.fx.push(Fx { kind: FxKind::Slam, x, y, timer: 60, flip: false });
            self.message(String::from("Krogg holt zum Stampfer aus! Weg da!"));
        }
        for dmg in hits {
            if self.mode == Mode::Play {
                self.damage_player(dmg);
            }
        }
    }

    fn update_bolts(&mut self) {
        let mut i = 0;
        while i < self.bolts.len() {
            let b = &mut self.bolts[i];
            let m = &self.mobs[b.target];
            if !m.alive {
                self.bolts.swap_remove(i);
                continue;
            }
            let tx = m.x;
            let ty = m.y - 6 * SUB;
            let dx = tx - b.x;
            let dy = ty - b.y;
            let d = isqrt(dist2(tx, ty, b.x, b.y)).max(1);
            if d <= 4 {
                let (t, dmg, slow) = (b.target, b.dmg, b.slow);
                self.bolts.swap_remove(i);
                self.damage_mob(t, dmg, slow);
                continue;
            }
            b.x += dx * 3 / d;
            b.y += dy * 3 / d;
            i += 1;
        }
    }

    fn update_world(&mut self) {
        for f in self.floats.iter_mut() {
            f.timer = f.timer.saturating_sub(1);
            if f.timer % 2 == 0 {
                f.y -= 1;
            }
        }
        self.floats.retain(|f| f.timer > 0);
        for f in self.fx.iter_mut() {
            f.timer = f.timer.saturating_sub(1);
        }
        self.fx.retain(|f| f.timer > 0);
        for h in self.herbs.iter_mut() {
            if *h > 0 {
                *h -= 1;
            }
        }
        if self.msg_timer > 0 {
            self.msg_timer -= 1;
            if self.msg_timer == 0 {
                self.hud_dirty = true;
            }
        }
        // Chat der anderen "Spieler"
        if self.chat_timer > 0 {
            self.chat_timer -= 1;
        } else {
            self.chat_timer = 1500 + rnd(1500) as u16;
            let line = CHAT[self.chat_idx % CHAT.len()];
            self.chat_idx += 1 + rnd(3) as usize;
            self.message(String::from(line));
        }
        // umherziehende Abenteurer
        for w in self.wanderers.iter_mut() {
            if w.timer > 0 {
                w.timer -= 1;
            } else {
                w.timer = 90 + rnd(200) as u16;
                w.tx = w.x + (rnd(160) - 80) * SUB;
                w.ty = w.y + (rnd(120) - 60) * SUB;
            }
            let dx = (w.tx - w.x).clamp(-18, 18);
            let dy = (w.ty - w.y).clamp(-18, 18);
            let mut moved = false;
            if dx != 0 && !blocked(w.x + dx, w.y) {
                w.x += dx;
                moved = true;
            } else if dx != 0 {
                w.tx = w.x;
            }
            if dy != 0 && !blocked(w.x, w.y + dy) {
                w.y += dy;
                moved = true;
            } else if dy != 0 {
                w.ty = w.y;
            }
            if moved {
                w.anim = w.anim.wrapping_add(1);
                if dx.abs() > dy.abs() {
                    w.dir = 2;
                    w.flip = dx < 0;
                } else {
                    w.dir = if dy < 0 { 1 } else { 0 };
                }
            }
        }
    }

    // -------------------------------------------------------------- Zeichnen
    fn camera(&self) -> (i32, i32) {
        let cx = (self.player.px() - 120).clamp(0, MAP_W * 16 - 240);
        let cy = (self.player.py() - 80).clamp(0, MAP_H * 16 - 160);
        (cx, cy)
    }

    fn draw_sprites(&self, frame: &mut GraphicsFrame) {
        let (cx, cy) = self.camera();
        let vis = |x: i32, y: i32| x > -40 && x < 280 && y > -40 && y < 200;

        // Schadenszahlen (oben)
        for f in &self.floats {
            let tag = match f.color {
                0 => &spr::DIGITS_Y,
                1 => &spr::DIGITS_R,
                _ => &spr::DIGITS_G,
            };
            let s = format!("{}", f.value);
            let n = s.len() as i32;
            let mut x = f.x - cx - n * 3;
            let y = f.y - cy;
            if f.color == 2 {
                show(frame, tag.sprite(10), x - 6, y, false);
            }
            for ch in s.bytes() {
                show(frame, tag.sprite((ch - b'0') as usize), x, y, false);
                x += 6;
            }
        }
        // Questmarker ueber NPCs
        for &(kind, x, y) in NPCS.iter() {
            let mk = self.npc_marker(kind);
            if mk > 0 {
                let bob = ((self.frame / 15) % 2) as i32;
                let s = if mk == 2 { spr::MARK_DONE.sprite(0) } else { spr::MARK_QUEST.sprite(0) };
                show(frame, s, x - cx - 4, y - cy - 20 - bob, false);
            }
        }
        // Geschosse
        for b in &self.bolts {
            let s = match b.kind {
                0 => spr::FROSTBOLT.sprite(0),
                1 => spr::FIREBALL.sprite(0),
                _ => spr::HOLYBOLT.sprite(0),
            };
            show(frame, s, b.x / SUB - cx - 4, b.y / SUB - cy - 4, false);
        }
        // Effekte
        for f in &self.fx {
            let (x, y) = (f.x / SUB - cx, f.y / SUB - cy);
            match f.kind {
                FxKind::Slash => show(frame, spr::SLASH.sprite(0), x - 8, y - 12, f.flip),
                FxKind::Heal => show(frame, spr::HEALFX.sprite(0), x - 8, y - 20 + (f.timer as i32 / 4), false),
                FxKind::Nova => show(frame, spr::NOVA.animation_sprite(f.timer as usize / 4), x - 16, y - 20, false),
                FxKind::Whirl => show(frame, spr::WHIRL.animation_sprite(f.timer as usize / 3), x - 16, y - 20, false),
                FxKind::Light => show(frame, spr::LIGHTWAVE.animation_sprite(f.timer as usize / 4), x - 16, y - 20, false),
                FxKind::Slam => {
                    if (f.timer / 6) % 2 == 0 {
                        show(frame, spr::NOVA.sprite(1), x - 16, y - 16, false);
                    }
                }
            }
        }

        // Figuren nach y sortiert (vorne zuerst)
        let mut list: Vec<(i32, u8, usize)> = Vec::new(); // (y, Art, Index)
        list.push((self.player.y / SUB, 0, 0));
        for (i, m) in self.mobs.iter().enumerate() {
            if m.alive && vis(m.x / SUB - cx, m.y / SUB - cy) {
                list.push((m.y / SUB, 1, i));
            }
        }
        for (i, &(_, x, y)) in NPCS.iter().enumerate() {
            if vis(x - cx, y - cy) {
                list.push((y, 2, i));
            }
        }
        for (i, w) in self.wanderers.iter().enumerate() {
            if vis(w.x / SUB - cx, w.y / SUB - cy) {
                list.push((w.y / SUB, 3, i));
            }
        }
        list.sort_by(|a, b| b.0.cmp(&a.0));
        for &(_, kind, i) in &list {
            match kind {
                0 => {
                    let p = &self.player;
                    let tag = class_tag(p.class, p.dir);
                    let f = if p.moving { (p.anim / 8) as usize } else { 0 };
                    show(frame, tag.animation_sprite(f), p.px() - cx - 8, p.py() - cy - 8, p.dir == 2 && p.flip);
                }
                1 => {
                    let m = &self.mobs[i];
                    if m.flash > 0 && m.flash % 2 == 1 {
                        continue;
                    }
                    let tag = match m.kind {
                        MOB_WOLF => &spr::WOLF,
                        MOB_BOAR => &spr::BOAR,
                        MOB_SPIDER => &spr::SPIDER,
                        MOB_KOBOLD => &spr::KOBOLD,
                        MOB_LURKER => &spr::LURKER,
                        _ => &spr::BOSS,
                    };
                    let f = (m.anim / 10) as usize;
                    if m.kind == MOB_BOSS {
                        show(frame, tag.animation_sprite(f / 2), m.x / SUB - cx - 16, m.y / SUB - cy - 24, m.flip);
                    } else {
                        show(frame, tag.animation_sprite(f), m.x / SUB - cx - 8, m.y / SUB - cy - 8, m.flip);
                    }
                }
                2 => {
                    let (k, x, y) = NPCS[i];
                    let tag = match k {
                        NPC_BRANDT => &spr::NPC_GUARD,
                        NPC_MIRA => &spr::NPC_HERBALIST,
                        NPC_OLAF => &spr::NPC_MERCHANT,
                        _ => &spr::NPC_VILLAGER,
                    };
                    show(frame, tag.sprite(0), x - cx - 8, y - cy - 8, false);
                }
                _ => {
                    let w = &self.wanderers[i];
                    let tag = class_tag(w.class, w.dir);
                    show(frame, tag.animation_sprite((w.anim / 8) as usize), w.x / SUB - cx - 8, w.y / SUB - cy - 8, w.dir == 2 && w.flip);
                }
            }
        }
        // Sammelobjekte und Spaeher
        for (i, &(x, y)) in HERBS.iter().enumerate() {
            if self.herbs[i] == 0 && vis(x - cx, y - cy) {
                show(frame, spr::HERB.sprite(0), x - cx - 8, y - cy - 8, false);
            }
        }
        if vis(SCOUT.0 - cx, SCOUT.1 - cy) {
            show(frame, spr::SCOUT.sprite(0), SCOUT.0 - cx - 8, SCOUT.1 - cy - 8, false);
        }
        // Zielmarkierung (hinter allem)
        if let Some(t) = self.valid_target() {
            let m = &self.mobs[t];
            let w = if m.kind == MOB_BOSS { 8 } else { 0 };
            show(frame, spr::TARGET.sprite(0), m.x / SUB - cx - 8 - w, m.y / SUB - cy + 4, false);
            if w > 0 {
                show(frame, spr::TARGET.sprite(0), m.x / SUB - cx, m.y / SUB - cy + 4, false);
            }
        }
    }

    fn draw_hud(&mut self, ui_bg: &mut RegularBackground) {
        ui::clear_all(ui_bg);
        let p = &self.player;
        // Spielerrahmen
        ui::panel(ui_bg, 0, 0, 10, 3);
        let n = ui::text(ui_bg, 0, 0, p.class.name(), true);
        ui::text(ui_bg, n + 1, 0, &format!("St.{}", p.level), false);
        ui::bar(ui_bg, 0, 1, 10, p.hp, p.max_hp(), UI_BAR_HP);
        let res_bar = if p.class.uses_rage() { UI_BAR_RAGE } else { UI_BAR_MP };
        ui::bar(ui_bg, 0, 2, 10, p.res, p.max_res(), res_bar);
        // Zielrahmen
        if let Some(t) = self.valid_target() {
            let m = &self.mobs[t];
            let def = m.def();
            ui::panel(ui_bg, 19, 0, 11, 2);
            let name = if m.kind == MOB_BOSS { "Krogg (Elite)" } else { def.name };
            let mut s = String::from(name);
            if s.chars().count() > 11 {
                s = s.chars().take(11).collect();
            }
            ui::text(ui_bg, 19, 0, &s, def.level > p.level + 2);
            ui::bar(ui_bg, 19, 1, 8, m.hp, def.hp, UI_BAR_HP);
            ui::text(ui_bg, 27, 1, &format!("{:>2}", def.level), false);
        }
        // Quest-Verfolgung
        let mut row = 3;
        for (q, qd) in QUESTS.iter().enumerate() {
            if row > 6 {
                break;
            }
            if self.quest_state[q] == QS_ACTIVE || self.quest_state[q] == QS_READY {
                let s = if self.quest_state[q] == QS_READY {
                    format!("{}: fertig", short_goal(qd.goal))
                } else {
                    format!("{} {}/{}", short_goal(qd.goal), self.quest_prog[q], qd.count)
                };
                let len = s.chars().count() as i32;
                ui::panel(ui_bg, 30 - len, row, len, 1);
                ui::text_right(ui_bg, 30, row, &s, self.quest_state[q] == QS_READY);
                row += 1;
            }
        }
        // Nachricht
        if self.msg_timer > 0 {
            let lines = ui::wrap(&self.msg, 30);
            let y0 = 16 - lines.len() as i32;
            for (i, l) in lines.iter().enumerate() {
                let len = l.chars().count() as i32;
                ui::panel(ui_bg, 0, y0 + i as i32, len, 1);
                ui::text(ui_bg, 0, y0 + i as i32, l, false);
            }
        }
        // Faehigkeiten
        let abs = p.class.abilities();
        let labels = ["A", "B", "R"];
        ui::panel(ui_bg, 0, 16, 13, 3);
        for (i, ab) in abs.iter().enumerate() {
            let x = (i as i32) * 4;
            let cd = p.cds[i].max(if p.gcd > 0 { 1 } else { 0 });
            let dim = cd > 0 || p.res < ab.cost;
            ui::icon(ui_bg, x, 16, ab.icon, dim);
            ui::text(ui_bg, x + 2, 16, labels[i], true);
            if p.cds[i] > 30 {
                ui::text(ui_bg, x + 2, 17, &format!("{}", (p.cds[i] + 59) / 60), false);
            }
        }
        ui::put(ui_bg, 12, 16, ui::ts(UI_POTION));
        ui::text(ui_bg, 12, 17, &format!("{}", p.potions.min(9)), false);
        ui::text(ui_bg, 0, 18, "SEL:Trank L:Ziel", false);
        // Gold
        let g = format!("{}", p.gold);
        let gl = g.chars().count() as i32;
        ui::panel(ui_bg, 29 - gl, 18, gl + 1, 1);
        ui::text(ui_bg, 29 - gl, 18, &g, true);
        ui::put(ui_bg, 29, 18, ui::ts(UI_COIN));
        // Erfahrung
        if p.level < MAX_LEVEL {
            ui::bar(ui_bg, 0, 19, 30, p.xp, xp_needed(p.level), UI_BAR_XP);
        } else {
            ui::bar(ui_bg, 0, 19, 30, 1, 1, UI_BAR_XP);
        }
    }

    fn draw_dialog(&self, ui_bg: &mut RegularBackground) {
        ui::clear_all(ui_bg);
        ui::window(ui_bg, 0, 11, 30, 9);
        if !self.dlg_speaker.is_empty() {
            ui::text(ui_bg, 1, 11, self.dlg_speaker, true);
        }
        let start = self.dlg_page * 5;
        for (i, l) in self.dlg_lines.iter().skip(start).take(5).enumerate() {
            ui::text(ui_bg, 1, 12 + i as i32, l, false);
        }
        let more = start + 5 < self.dlg_lines.len();
        let hint = if more {
            "A: weiter"
        } else {
            match self.dlg_action {
                DialogAction::Offer(_) => "A: Annehmen  B: Ablehnen",
                DialogAction::TurnIn(_) => "A: Belohnung annehmen",
                DialogAction::None => "A: Schließen",
            }
        };
        ui::text_right(ui_bg, 29, 18, hint, true);
    }

    fn draw_shop(&self, ui_bg: &mut RegularBackground) {
        ui::clear_all(ui_bg);
        ui::window(ui_bg, 1, 2, 28, 15);
        ui::text(ui_bg, 2, 2, "Händler Olaf", true);
        ui::text(ui_bg, 2, 3, "Was darf es sein?", false);
        let p = &self.player;
        let items = self.shop_items();
        for (i, (name, price)) in items.iter().enumerate() {
            let y = 5 + i as i32 * 2;
            ui::text(ui_bg, 2, y, if i as i32 == self.sel { ">" } else { " " }, true);
            ui::text(ui_bg, 4, y, name, i as i32 == self.sel);
            if *price > 0 {
                ui::text_right(ui_bg, 26, y, &format!("{}", price), false);
                ui::put(ui_bg, 26, y, ui::ts(UI_COIN));
            }
        }
        ui::text(ui_bg, 2, 14, &format!("Dein Gold: {}", p.gold), false);
        ui::put(ui_bg, 14 + format!("{}", p.gold).len() as i32, 14, ui::ts(UI_COIN));
        ui::text(ui_bg, 2, 15, "A: Kaufen  B: Zurück", true);
    }

    fn shop_items(&self) -> Vec<(String, i32)> {
        let p = &self.player;
        let mut v = Vec::new();
        v.push((format!("Heiltrank ({} Stück)", p.potions), POTION_PRICE));
        if p.weapon < 3 {
            v.push((String::from(p.class.weapon_name(p.weapon + 1)), WEAPON_PRICE[p.weapon as usize]));
        } else {
            v.push((String::from("(beste Waffe)"), 0));
        }
        if p.armor < 3 {
            v.push((String::from(armor_name(p.armor + 1)), ARMOR_PRICE[p.armor as usize]));
        } else {
            v.push((String::from("(beste Rüstung)"), 0));
        }
        v
    }

    fn buy(&mut self) {
        let items = self.shop_items();
        let (_, price) = &items[self.sel as usize];
        let price = *price;
        if price == 0 {
            return;
        }
        if self.player.gold < price {
            snd_hit();
            return;
        }
        self.player.gold -= price;
        match self.sel {
            0 => self.player.potions += 1,
            1 => self.player.weapon += 1,
            _ => {
                self.player.armor += 1;
                let mh = self.player.max_hp();
                self.player.hp = mh;
            }
        }
        snd_cast();
    }

    fn draw_menu(&self, ui_bg: &mut RegularBackground) {
        ui::clear_all(ui_bg);
        ui::window(ui_bg, 0, 0, 30, 20);
        let p = &self.player;
        ui::text(ui_bg, 1, 0, if self.menu_page == 0 { "[Questlog]  Charakter" } else { " Questlog  [Charakter]" }, true);
        if self.menu_page == 0 {
            let mut y = 2;
            let mut any = false;
            for (q, qd) in QUESTS.iter().enumerate() {
                let st = self.quest_state[q];
                if st == QS_ACTIVE || st == QS_READY {
                    any = true;
                    ui::text(ui_bg, 1, y, qd.title, true);
                    let s = if st == QS_READY {
                        format!("Fertig! Zurück zu {}", NPC_NAMES[qd.giver as usize])
                    } else {
                        format!("{}: {}/{}", goal_text(qd.goal), self.quest_prog[q], qd.count)
                    };
                    ui::text(ui_bg, 2, y + 1, &s, false);
                    y += 3;
                    if y > 16 {
                        break;
                    }
                }
            }
            if !any {
                ui::text(ui_bg, 1, 2, "Keine aktiven Quests.", false);
                ui::text(ui_bg, 1, 4, "Sprich mit Leuten mit", false);
                ui::text(ui_bg, 1, 5, "einem ! über dem Kopf.", false);
            }
            let done = self.quest_state.iter().filter(|&&s| s == QS_DONE).count();
            ui::text(ui_bg, 1, 17, &format!("Abgeschlossen: {}/{}", done, QUESTS.len()), false);
        } else {
            ui::text(ui_bg, 1, 2, &format!("{}, Stufe {}", p.class.name(), p.level), true);
            if p.level < MAX_LEVEL {
                ui::text(ui_bg, 1, 3, &format!("Erfahrung: {}/{}", p.xp, xp_needed(p.level)), false);
            } else {
                ui::text(ui_bg, 1, 3, "Höchststufe erreicht!", false);
            }
            ui::text(ui_bg, 1, 5, &format!("Leben:   {}/{}", p.hp, p.max_hp()), false);
            let rn = if p.class.uses_rage() { "Wut:" } else { "Mana:" };
            ui::text(ui_bg, 1, 6, &format!("{:<8} {}/{}", rn, p.res, p.max_res()), false);
            ui::text(ui_bg, 1, 7, &format!("Angriff: {}", p.atk()), false);
            ui::text(ui_bg, 1, 9, &format!("Waffe:   {}", p.class.weapon_name(p.weapon)), false);
            ui::text(ui_bg, 1, 10, &format!("Rüstung: {}", armor_name(p.armor)), false);
            ui::text(ui_bg, 1, 11, &format!("Tränke:  {}   Gold: {}", p.potions, p.gold), false);
            let abs = p.class.abilities();
            for (i, ab) in abs.iter().enumerate() {
                let x = 1 + i as i32 * 9;
                ui::icon(ui_bg, x, 13, ab.icon, false);
                let mut nm = String::from(ab.name);
                if nm.chars().count() > 7 {
                    nm = nm.chars().take(7).collect();
                }
                ui::text(ui_bg, x + 2, 13, &nm, false);
                ui::text(ui_bg, x + 2, 14, &format!("{} {}", ["A", "B", "R"][i], if ab.cost > 0 { format!("{}", ab.cost) } else { String::new() }), true);
            }
        }
        ui::text(ui_bg, 1, 18, "L/R: Seite  SEL: Speichern", false);
        ui::text_right(ui_bg, 29, 19, "B: Zurück", true);
    }
}

fn step_towards(m: &mut Mob, tx: i32, ty: i32, speed: i32) {
    let dx = tx - m.x;
    let dy = ty - m.y;
    if dx.abs() <= speed && dy.abs() <= speed {
        return;
    }
    let sx = dx.clamp(-speed, speed);
    let sy = dy.clamp(-speed, speed);
    if sx != 0 && !blocked(m.x + sx, m.y) {
        m.x += sx;
    }
    if sy != 0 && !blocked(m.x, m.y + sy) {
        m.y += sy;
    }
    if sx != 0 {
        m.flip = sx < 0;
    }
}

fn isqrt(v: i32) -> i32 {
    if v <= 0 {
        return 0;
    }
    let mut x = v;
    let mut y = (x + 1) / 2;
    while y < x {
        x = y;
        y = (x + v / x) / 2;
    }
    x
}

fn short_goal(g: Goal) -> &'static str {
    match g {
        Goal::Kill(MOB_WOLF) => "Wölfe",
        Goal::Kill(MOB_SPIDER) => "Spinnen",
        Goal::Kill(MOB_KOBOLD) => "Kobolde",
        Goal::Kill(_) => "Krogg",
        Goal::Collect(ITEM_TUSK) => "Hauer",
        Goal::Collect(ITEM_LILY) => "Lilien",
        Goal::Collect(_) => "Kerzen",
        Goal::FindScout => "Späher",
    }
}

fn goal_text(g: Goal) -> &'static str {
    match g {
        Goal::Kill(MOB_WOLF) => "Grauwölfe getötet",
        Goal::Kill(MOB_SPIDER) => "Moorspinnen getötet",
        Goal::Kill(MOB_KOBOLD) => "Grubenkobolde getötet",
        Goal::Kill(_) => "Krogg besiegt",
        Goal::Collect(ITEM_TUSK) => "Eberhauer",
        Goal::Collect(ITEM_LILY) => "Moorlilien",
        Goal::Collect(_) => "Koboldkerzen",
        Goal::FindScout => "Späher gefunden",
    }
}

fn class_tag(c: Class, dir: u8) -> &'static agb::display::object::Tag {
    match (c, dir) {
        (Class::Warrior, 0) => &spr::WARRIOR_DOWN,
        (Class::Warrior, 1) => &spr::WARRIOR_UP,
        (Class::Warrior, _) => &spr::WARRIOR_SIDE,
        (Class::Mage, 0) => &spr::MAGE_DOWN,
        (Class::Mage, 1) => &spr::MAGE_UP,
        (Class::Mage, _) => &spr::MAGE_SIDE,
        (Class::Priest, 0) => &spr::PRIEST_DOWN,
        (Class::Priest, 1) => &spr::PRIEST_UP,
        (Class::Priest, _) => &spr::PRIEST_SIDE,
    }
}

fn show(frame: &mut GraphicsFrame, sprite: &'static Sprite, x: i32, y: i32, flip: bool) {
    show_prio(frame, sprite, x, y, flip, Priority::P1);
}

fn show_prio(frame: &mut GraphicsFrame, sprite: &'static Sprite, x: i32, y: i32, flip: bool, prio: Priority) {
    if x < -64 || x > 240 || y < -64 || y > 160 {
        return;
    }
    Object::new(sprite).set_pos((x, y)).set_hflip(flip).set_priority(prio).show(frame);
}

// ------------------------------------------------------------------ Ton
fn snd_reg(addr: usize, v: u16) {
    unsafe { core::ptr::write_volatile(addr as *mut u16, v) }
}
fn snd_init() {
    snd_reg(0x0400_0084, 0x0080); // SOUNDCNT_X: an
    snd_reg(0x0400_0080, 0xFF77); // SOUNDCNT_L: alle Kanaele, volle Lautstaerke
    snd_reg(0x0400_0082, 0x0002); // SOUNDCNT_H: PSG 100%
}
fn tone(freq: u16, env: u16) {
    snd_reg(0x0400_0068, 0x0080 | env); // SOUND2CNT_L: 50% Puls, Huellkurve
    snd_reg(0x0400_006C, 0x8000 | (freq & 0x7FF)); // SOUND2CNT_H: Start
}
fn noise(env: u16, freq: u16) {
    snd_reg(0x0400_0078, env);
    snd_reg(0x0400_007C, 0x8000 | freq);
}
fn snd_swing() {
    noise(0x7100, 0x0021);
}
fn snd_hit() {
    noise(0xA200, 0x0054);
}
fn snd_cast() {
    tone(1750, 0x9200);
}
fn snd_menu() {
    tone(1900, 0x6100);
}
fn jingle() {
    tone(1840, 0xF400);
}

// ------------------------------------------------------------------ Hauptprogramm
#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    gfx.set_background_palettes(bg::PALETTES);
    let mut input = ButtonController::new();
    snd_init();

    let mut save: Option<SaveSlotManager> = gba.save.init_sram(1, SAVE_MAGIC).ok();

    let world_bg = RegularBackground::new(Priority::P3, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
    let mut world = InfiniteScrolledMap::new(world_bg);
    let mut ui_bg = RegularBackground::new(Priority::P0, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);

    let mut game = Game::new();
    game.has_save = save.as_mut().map_or(false, |s| s.read::<SaveData>(0).is_ok());
    let mut redraw = true;
    let mut title_timer: u32 = 0;
    let mut class_sel: i32 = 0;

    loop {
        input.update();
        let mut frame = gfx.frame();

        match game.mode {
            Mode::Title => {
                title_timer = title_timer.wrapping_add(1);
                if redraw {
                    ui::fill_black(&mut ui_bg);
                    ui::big_title(&mut ui_bg, 8, 3, "ELDMOOR");
                    ui::text(&mut ui_bg, 4, 6, "Chroniken der Grenzlande", false);
                    if game.has_save {
                        ui::text(&mut ui_bg, 9, 11, "  Fortsetzen", true);
                        ui::text(&mut ui_bg, 9, 13, "  Neues Spiel", true);
                    } else {
                        ui::text(&mut ui_bg, 8, 12, "START drücken", true);
                    }
                    ui::text(&mut ui_bg, 3, 18, "Für Analog Pocket und GBA", false);
                    redraw = false;
                }
                if game.has_save {
                    ui::text(&mut ui_bg, 9, 11, if game.sel == 0 { ">" } else { " " }, true);
                    ui::text(&mut ui_bg, 9, 13, if game.sel == 1 { ">" } else { " " }, true);
                    if input.is_just_pressed(Button::Up) || input.is_just_pressed(Button::Down) {
                        game.sel = 1 - game.sel;
                        snd_menu();
                    }
                }
                if input.is_just_pressed(Button::Start) || input.is_just_pressed(Button::A) {
                    snd_cast();
                    if game.has_save && game.sel == 0 {
                        if let Some(d) = save.as_mut().and_then(|s| s.read::<SaveData>(0).ok()) {
                            game.load_data(&d);
                        }
                        game.mode = Mode::Play;
                        game.message(String::from("Willkommen zurück in Lindhain!"));
                    } else {
                        game.mode = Mode::ClassSelect;
                    }
                    redraw = true;
                }
            }
            Mode::ClassSelect => {
                if input.is_just_pressed(Button::Left) {
                    class_sel = (class_sel + 2) % 3;
                    redraw = true;
                    snd_menu();
                }
                if input.is_just_pressed(Button::Right) {
                    class_sel = (class_sel + 1) % 3;
                    redraw = true;
                    snd_menu();
                }
                if redraw {
                    ui::fill_black(&mut ui_bg);
                    ui::text(&mut ui_bg, 6, 1, "Wähle deine Klasse", true);
                    let c = Class::from_u8(class_sel as u8);
                    let nm = c.name();
                    ui::text(&mut ui_bg, 15 - nm.chars().count() as i32 / 2, 9, nm, true);
                    for (i, l) in ui::wrap(c.description(), 26).iter().enumerate() {
                        ui::text(&mut ui_bg, 2, 11 + i as i32, l, false);
                    }
                    for (i, ab) in c.abilities().iter().enumerate() {
                        ui::icon(&mut ui_bg, 1 + i as i32 * 10, 15, ab.icon, false);
                        let n: String = ab.name.chars().take(7).collect();
                        ui::text(&mut ui_bg, 3 + i as i32 * 10, 15, &n, false);
                        ui::text(&mut ui_bg, 3 + i as i32 * 10, 16, ["A", "B", "R"][i], true);
                    }
                    ui::text(&mut ui_bg, 2, 18, "< >: Wählen     A: Los!", true);
                    redraw = false;
                }
                for k in 0..3 {
                    let c = Class::from_u8(k as u8);
                    let sel = k == class_sel;
                    let tag = class_tag(c, 0);
                    let f = if sel { (title_timer / 10) as usize } else { 0 };
                    show_prio(&mut frame, tag.animation_sprite(f), 56 + k * 56, 40 + if sel { 0 } else { 4 }, false, Priority::P0);
                }
                title_timer = title_timer.wrapping_add(1);
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::Start) {
                    let class = Class::from_u8(class_sel as u8);
                    let has_save = game.has_save;
                    game = Game::new();
                    game.has_save = has_save;
                    game.player = Player::new(class);
                    game.mode = Mode::Play;
                    game.open_dialog(
                        "Lindhain",
                        "Willkommen in Lindhain, Abenteurer! Die Grenzlande sind in Gefahr. Sprich mit Leuten, über denen ein gelbes ! schwebt. A: sprechen, angreifen. L: Ziel wechseln.",
                        DialogAction::None,
                    );
                    snd_cast();
                    redraw = true;
                }
            }
            Mode::Play => {
                game.update_play(&input);
                if game.mode != Mode::Play {
                    redraw = true;
                }
            }
            Mode::Dialog => {
                let more = (game.dlg_page + 1) * 5 < game.dlg_lines.len();
                if input.is_just_pressed(Button::A) {
                    snd_menu();
                    if more {
                        game.dlg_page += 1;
                    } else {
                        game.mode = Mode::Play;
                        match game.dlg_action {
                            DialogAction::Offer(q) => game.accept_quest(q),
                            DialogAction::TurnIn(q) => {
                                game.turn_in(q);
                                if let Some(s) = save.as_mut() {
                                    let _ = s.write(0, &game.save_data(), &());
                                    game.has_save = true;
                                }
                            }
                            DialogAction::None => {}
                        }
                    }
                    redraw = true;
                } else if input.is_just_pressed(Button::B) && !more {
                    game.mode = Mode::Play;
                    redraw = true;
                }
            }
            Mode::Shop => {
                if input.is_just_pressed(Button::Up) {
                    game.sel = (game.sel + 2) % 3;
                    redraw = true;
                    snd_menu();
                }
                if input.is_just_pressed(Button::Down) {
                    game.sel = (game.sel + 1) % 3;
                    redraw = true;
                    snd_menu();
                }
                if input.is_just_pressed(Button::A) {
                    game.buy();
                    redraw = true;
                }
                if input.is_just_pressed(Button::B) || input.is_just_pressed(Button::Start) {
                    game.mode = Mode::Play;
                    redraw = true;
                }
            }
            Mode::Menu => {
                if input.is_just_pressed(Button::L) || input.is_just_pressed(Button::R) || input.is_just_pressed(Button::Left) || input.is_just_pressed(Button::Right) {
                    game.menu_page = 1 - game.menu_page;
                    redraw = true;
                    snd_menu();
                }
                if input.is_just_pressed(Button::Select) {
                    if let Some(s) = save.as_mut() {
                        if s.write(0, &game.save_data(), &()).is_ok() {
                            game.has_save = true;
                            game.message(String::from("Spiel gespeichert."));
                        } else {
                            game.message(String::from("Speichern fehlgeschlagen!"));
                        }
                    } else {
                        game.message(String::from("Kein Speicher verfügbar."));
                    }
                    game.mode = Mode::Play;
                    redraw = true;
                }
                if input.is_just_pressed(Button::B) || input.is_just_pressed(Button::Start) {
                    game.mode = Mode::Play;
                    redraw = true;
                }
            }
            Mode::Dead => {
                if redraw {
                    ui::clear_all(&mut ui_bg);
                    ui::window(&mut ui_bg, 4, 6, 22, 7);
                    ui::text(&mut ui_bg, 6, 7, "Du bist gestorben.", true);
                    ui::text(&mut ui_bg, 6, 9, "Dein Geist kehrt zum", false);
                    ui::text(&mut ui_bg, 6, 10, "Friedhof zurück.", false);
                    ui::text(&mut ui_bg, 6, 11, "A: Wiederbeleben", true);
                    redraw = false;
                }
                if input.is_just_pressed(Button::A) {
                    let p = &mut game.player;
                    p.x = GRAVEYARD.0 * SUB;
                    p.y = GRAVEYARD.1 * SUB;
                    p.hp = p.max_hp() / 2;
                    if !p.class.uses_rage() {
                        p.res = p.max_res() / 2;
                    } else {
                        p.res = 0;
                    }
                    p.target = None;
                    game.bolts.clear();
                    game.mode = Mode::Play;
                    game.message(String::from("Du wurdest wiederbelebt."));
                    redraw = true;
                }
            }
        }

        // Zeichnen
        let in_world = !matches!(game.mode, Mode::Title | Mode::ClassSelect);
        if in_world {
            let (cx, cy) = game.camera();
            world.set_scroll_pos((cx, cy), |p| {
                let mx = p.x.div_euclid(2);
                let my = p.y.div_euclid(2);
                let meta = if mx < 0 || my < 0 || mx >= MAP_W || my >= MAP_H {
                    T_TREE
                } else {
                    MAP[(my * MAP_W + mx) as usize]
                };
                let idx = META_BASE + meta as usize * 4 + (p.y.rem_euclid(2) * 2 + p.x.rem_euclid(2)) as usize;
                (&bg::TILES.tiles, bg::TILES.tile_settings[idx])
            });
            if game.mode != Mode::Menu {
                game.draw_sprites(&mut frame);
            }
            match game.mode {
                Mode::Play => {
                    if game.hud_dirty || redraw {
                        game.draw_hud(&mut ui_bg);
                        game.hud_dirty = false;
                        redraw = false;
                    }
                }
                Mode::Dialog => {
                    if redraw {
                        game.draw_dialog(&mut ui_bg);
                        redraw = false;
                    }
                }
                Mode::Shop => {
                    if redraw {
                        game.draw_shop(&mut ui_bg);
                        redraw = false;
                    }
                }
                Mode::Menu => {
                    if redraw {
                        game.draw_menu(&mut ui_bg);
                        redraw = false;
                    }
                }
                _ => {}
            }
            world.show(&mut frame);
        }
        ui_bg.show(&mut frame);
        frame.commit();
    }
}
