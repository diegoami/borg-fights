PRAGMA user_version = 3;

CREATE TABLE ordinary_start (
    ordinal INTEGER PRIMARY KEY CHECK (ordinal BETWEEN 1 AND 360),
    seed INTEGER NOT NULL UNIQUE,
    race TEXT NOT NULL,
    character_class TEXT NOT NULL,
    run_id TEXT UNIQUE REFERENCES run
);

CREATE TABLE ordinary_depth_exposure (
    run_id TEXT NOT NULL REFERENCES run,
    depth INTEGER NOT NULL CHECK (depth > 0),
    dungeon_turns INTEGER NOT NULL CHECK (dungeon_turns >= 0),
    PRIMARY KEY (run_id, depth)
);

CREATE TABLE ordinary_recall_overlap (
    fight_id TEXT NOT NULL REFERENCES fight,
    source_id TEXT NOT NULL REFERENCES source,
    charged_line INTEGER NOT NULL,
    arrival_line INTEGER NOT NULL CHECK (arrival_line > charged_line),
    charged_turn INTEGER NOT NULL,
    arrival_turn INTEGER NOT NULL CHECK (arrival_turn >= charged_turn),
    PRIMARY KEY (fight_id, charged_line)
);
