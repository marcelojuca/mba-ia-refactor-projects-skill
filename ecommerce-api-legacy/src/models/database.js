const sqlite3 = require('sqlite3');

const SCHEMA = [
    'PRAGMA foreign_keys = ON',
    `CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        pass TEXT NOT NULL
    )`,
    `CREATE TABLE courses (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        price REAL NOT NULL,
        active INTEGER NOT NULL DEFAULT 1
    )`,
    `CREATE TABLE enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id),
        course_id INTEGER NOT NULL REFERENCES courses(id)
    )`,
    `CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER NOT NULL REFERENCES enrollments(id),
        amount REAL NOT NULL,
        status TEXT NOT NULL
    )`,
    `CREATE TABLE audit_logs (
        id INTEGER PRIMARY KEY,
        action TEXT NOT NULL,
        created_at DATETIME NOT NULL
    )`,
];

/**
 * Opens a SQLite connection and exposes a promise-based API.
 * All transactions are serialized: the app shares one connection, so two
 * interleaved BEGINs would otherwise mix their statements.
 */
function openDatabase({ filename = ':memory:', verbose = false } = {}) {
    const driver = verbose ? sqlite3.verbose() : sqlite3;
    const connection = new driver.Database(filename);

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        connection.run(sql, params, function onRun(err) {
            if (err) reject(err);
            else resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const get = (sql, params = []) => new Promise((resolve, reject) => {
        connection.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const all = (sql, params = []) => new Promise((resolve, reject) => {
        connection.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
    const close = () => new Promise((resolve, reject) => {
        connection.close((err) => (err ? reject(err) : resolve()));
    });

    let queue = Promise.resolve();
    const transaction = (work) => {
        const result = queue.then(async () => {
            await run('BEGIN IMMEDIATE');
            try {
                const value = await work();
                await run('COMMIT');
                return value;
            } catch (err) {
                await run('ROLLBACK').catch(() => {});
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    return { run, get, all, close, transaction };
}

async function createSchema(db) {
    for (const statement of SCHEMA) {
        await db.run(statement);
    }
}

module.exports = { openDatabase, createSchema };
