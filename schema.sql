PRAGMA foreign_keys = ON;
CREATE TABLE client (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE brief (
  id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL REFERENCES client(id),
  title TEXT NOT NULL, rate INTEGER NOT NULL CHECK(rate > 0),
  channels INTEGER NOT NULL CHECK(channels > 0),
  bits INTEGER NOT NULL CHECK(bits IN (8,16,24,32)),
  seconds INTEGER NOT NULL CHECK(seconds > 0)
);
CREATE TABLE revision (
  id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL REFERENCES brief(id),
  version INTEGER NOT NULL CHECK(version > 0), filename TEXT NOT NULL,
  rate INTEGER NOT NULL, channels INTEGER NOT NULL,
  bits INTEGER NOT NULL, frames INTEGER NOT NULL CHECK(frames >= 0),
  UNIQUE (brief_id, version)
);
CREATE TABLE finding (
  revision_id INTEGER NOT NULL REFERENCES revision(id),
  code TEXT NOT NULL CHECK(code IN ('RATE','CHANNELS','BITS','DURATION')),
  PRIMARY KEY (revision_id, code)
);
INSERT INTO client VALUES (1,'Учебная игровая студия');
INSERT INTO brief VALUES (229,1,'Меню обсерватории',48000,2,16,8);
