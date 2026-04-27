import SQLite from 'react-native-sqlite-storage';
import { Platform } from 'react-native';

SQLite.enablePromise(true);

const DATABASE_NAME = 'chongzi_diagnosis.db';
const DATABASE_VERSION = '1.0';
const DATABASE_DISPLAY_NAME = 'Chongzi Pest Detection Database';
const DATABASE_SIZE = 2000000;

let db = null;

const DIAGNOSIS_TABLE = `
  CREATE TABLE IF NOT EXISTS diagnosis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    offline_id TEXT UNIQUE,
    user_id TEXT,
    image_uri TEXT,
    disease_name TEXT,
    confidence REAL,
    latitude REAL,
    longitude REAL,
    location_name TEXT,
    is_offline INTEGER DEFAULT 1,
    cloud_review_status TEXT DEFAULT 'pending',
    cloud_review_comment TEXT,
    pesticide_recommendation TEXT,
    notes TEXT,
    created_at TEXT,
    synced_at TEXT,
    is_synced INTEGER DEFAULT 0
  )
`;

const PESTICIDE_TABLE = `
  CREATE TABLE IF NOT EXISTS pesticide (
    id INTEGER PRIMARY KEY,
    name TEXT,
    brand TEXT,
    active_ingredient TEXT,
    concentration TEXT,
    category TEXT,
    target_diseases TEXT,
    usage_method TEXT,
    dosage TEXT,
    safety_interval TEXT,
    precautions TEXT
  )
`;

const REGION_TABLE = `
  CREATE TABLE IF NOT EXISTS region (
    id INTEGER PRIMARY KEY,
    name TEXT,
    province TEXT,
    city TEXT,
    district TEXT,
    latitude_min REAL,
    latitude_max REAL,
    longitude_min REAL,
    longitude_max REAL,
    common_diseases TEXT,
    climate_zone TEXT,
    soil_type TEXT
  )
`;

const SETTINGS_TABLE = `
  CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT
  )
`;

const DIAGNOSIS_INDEX = `CREATE INDEX IF NOT EXISTS idx_diagnosis_created ON diagnosis(created_at)`;
const DIAGNOSIS_SYNC_INDEX = `CREATE INDEX IF NOT EXISTS idx_diagnosis_synced ON diagnosis(is_synced)`;
const DIAGNOSIS_OFFLINE_ID_INDEX = `CREATE INDEX IF NOT EXISTS idx_diagnosis_offline_id ON diagnosis(offline_id)`;

export const initDatabase = async () => {
  try {
    if (Platform.OS === 'web') {
      console.log('SQLite is not available on web. Using AsyncStorage fallback.');
      return null;
    }

    db = await SQLite.openDatabase(
      DATABASE_NAME,
      DATABASE_VERSION,
      DATABASE_DISPLAY_NAME,
      DATABASE_SIZE
    );

    await db.transaction((tx) => {
      tx.executeSql(DIAGNOSIS_TABLE);
      tx.executeSql(PESTICIDE_TABLE);
      tx.executeSql(REGION_TABLE);
      tx.executeSql(SETTINGS_TABLE);
      tx.executeSql(DIAGNOSIS_INDEX);
      tx.executeSql(DIAGNOSIS_SYNC_INDEX);
      tx.executeSql(DIAGNOSIS_OFFLINE_ID_INDEX);
    });

    console.log('Database initialized successfully');
    return db;
  } catch (error) {
    console.error('Database initialization error:', error);
    throw error;
  }
};

export const getDatabase = () => {
  if (!db) {
    throw new Error('Database not initialized. Call initDatabase() first.');
  }
  return db;
};

export const closeDatabase = async () => {
  if (db) {
    await db.close();
    db = null;
    console.log('Database closed');
  }
};

export const diagnosisDb = {
  insert: async (diagnosis) => {
    const database = getDatabase();
    const offlineId = diagnosis.offline_id || `offline_${Date.now()}`;
    const now = new Date().toISOString();

    const query = `
      INSERT INTO diagnosis (
        offline_id, user_id, image_uri, disease_name, confidence,
        latitude, longitude, location_name, is_offline, cloud_review_status,
        cloud_review_comment, pesticide_recommendation, notes,
        created_at, is_synced
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `;

    const params = [
      offlineId,
      diagnosis.user_id || null,
      diagnosis.image_uri || null,
      diagnosis.disease_name || null,
      diagnosis.confidence || null,
      diagnosis.latitude || null,
      diagnosis.longitude || null,
      diagnosis.location_name || null,
      diagnosis.is_offline ? 1 : 0,
      diagnosis.cloud_review_status || 'pending',
      diagnosis.cloud_review_comment || null,
      diagnosis.pesticide_recommendation ? JSON.stringify(diagnosis.pesticide_recommendation) : null,
      diagnosis.notes || null,
      diagnosis.created_at || now,
      diagnosis.is_synced ? 1 : 0,
    ];

    const [results] = await database.executeSql(query, params);
    return {
      id: results.insertId,
      offline_id: offlineId,
      ...diagnosis,
    };
  },

  getById: async (id) => {
    const database = getDatabase();
    const query = 'SELECT * FROM diagnosis WHERE id = ?';
    const [results] = await database.executeSql(query, [id]);
    
    if (results.rows.length === 0) {
      return null;
    }

    const row = results.rows.item(0);
    return {
      ...row,
      pesticide_recommendation: row.pesticide_recommendation 
        ? JSON.parse(row.pesticide_recommendation) 
        : null,
    };
  },

  getByOfflineId: async (offlineId) => {
    const database = getDatabase();
    const query = 'SELECT * FROM diagnosis WHERE offline_id = ?';
    const [results] = await database.executeSql(query, [offlineId]);
    
    if (results.rows.length === 0) {
      return null;
    }

    const row = results.rows.item(0);
    return {
      ...row,
      pesticide_recommendation: row.pesticide_recommendation 
        ? JSON.parse(row.pesticide_recommendation) 
        : null,
    };
  },

  getAll: async (limit = 100, offset = 0) => {
    const database = getDatabase();
    const query = `
      SELECT * FROM diagnosis 
      ORDER BY created_at DESC 
      LIMIT ? OFFSET ?
    `;
    const [results] = await database.executeSql(query, [limit, offset]);

    const diagnoses = [];
    for (let i = 0; i < results.rows.length; i++) {
      const row = results.rows.item(i);
      diagnoses.push({
        ...row,
        pesticide_recommendation: row.pesticide_recommendation 
          ? JSON.parse(row.pesticide_recommendation) 
          : null,
      });
    }
    return diagnoses;
  },

  getUnsynced: async (limit = 100) => {
    const database = getDatabase();
    const query = `
      SELECT * FROM diagnosis 
      WHERE is_synced = 0 
      ORDER BY created_at ASC 
      LIMIT ?
    `;
    const [results] = await database.executeSql(query, [limit]);

    const diagnoses = [];
    for (let i = 0; i < results.rows.length; i++) {
      const row = results.rows.item(i);
      diagnoses.push({
        ...row,
        pesticide_recommendation: row.pesticide_recommendation 
          ? JSON.parse(row.pesticide_recommendation) 
          : null,
      });
    }
    return diagnoses;
  },

  markAsSynced: async (id, cloudDiagnosisId = null) => {
    const database = getDatabase();
    const now = new Date().toISOString();
    const query = `
      UPDATE diagnosis 
      SET is_synced = 1, synced_at = ?, id = COALESCE(?, id)
      WHERE id = ?
    `;
    
    await database.executeSql(query, [now, cloudDiagnosisId, id]);
    return true;
  },

  update: async (id, updates) => {
    const database = getDatabase();
    const allowedFields = [
      'user_id', 'disease_name', 'confidence', 'cloud_review_status',
      'cloud_review_comment', 'notes', 'is_synced', 'synced_at'
    ];

    const setClauses = [];
    const params = [];

    for (const [key, value] of Object.entries(updates)) {
      if (allowedFields.includes(key)) {
        setClauses.push(`${key} = ?`);
        if (key === 'pesticide_recommendation') {
          params.push(value ? JSON.stringify(value) : null);
        } else if (key === 'is_synced' || key === 'is_offline') {
          params.push(value ? 1 : 0);
        } else {
          params.push(value);
        }
      }
    }

    if (setClauses.length === 0) {
      return false;
    }

    params.push(id);
    const query = `UPDATE diagnosis SET ${setClauses.join(', ')} WHERE id = ?`;
    
    await database.executeSql(query, params);
    return true;
  },

  delete: async (id) => {
    const database = getDatabase();
    const query = 'DELETE FROM diagnosis WHERE id = ?';
    await database.executeSql(query, [id]);
    return true;
  },

  getCount: async () => {
    const database = getDatabase();
    const query = 'SELECT COUNT(*) as count FROM diagnosis';
    const [results] = await database.executeSql(query);
    return results.rows.item(0).count;
  },

  getStats: async () => {
    const database = getDatabase();
    
    const queries = [
      'SELECT COUNT(*) as total FROM diagnosis',
      'SELECT COUNT(*) as unsynced FROM diagnosis WHERE is_synced = 0',
      'SELECT COUNT(*) as offline FROM diagnosis WHERE is_offline = 1',
      'SELECT COUNT(*) as pending_review FROM diagnosis WHERE cloud_review_status = "pending"',
    ];

    const [totalResult] = await database.executeSql(queries[0]);
    const [unsyncedResult] = await database.executeSql(queries[1]);
    const [offlineResult] = await database.executeSql(queries[2]);
    const [pendingResult] = await database.executeSql(queries[3]);

    return {
      total: totalResult.rows.item(0).total,
      unsynced: unsyncedResult.rows.item(0).unsynced,
      offline: offlineResult.rows.item(0).offline,
      pending_review: pendingResult.rows.item(0).pending_review,
    };
  },
};

export const pesticideDb = {
  insertOrReplace: async (pesticide) => {
    const database = getDatabase();
    const query = `
      INSERT OR REPLACE INTO pesticide (
        id, name, brand, active_ingredient, concentration,
        category, target_diseases, usage_method, dosage,
        safety_interval, precautions
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `;

    const params = [
      pesticide.id || null,
      pesticide.name || null,
      pesticide.brand || null,
      pesticide.active_ingredient || null,
      pesticide.concentration || null,
      pesticide.category || null,
      pesticide.target_diseases ? JSON.stringify(pesticide.target_diseases) : null,
      pesticide.usage_method || null,
      pesticide.dosage || null,
      pesticide.safety_interval || null,
      pesticide.precautions ? JSON.stringify(pesticide.precautions) : null,
    ];

    await database.executeSql(query, params);
    return true;
  },

  getAll: async () => {
    const database = getDatabase();
    const query = 'SELECT * FROM pesticide';
    const [results] = await database.executeSql(query);

    const pesticides = [];
    for (let i = 0; i < results.rows.length; i++) {
      const row = results.rows.item(i);
      pesticides.push({
        ...row,
        target_diseases: row.target_diseases ? JSON.parse(row.target_diseases) : [],
        precautions: row.precautions ? JSON.parse(row.precautions) : [],
      });
    }
    return pesticides;
  },

  getById: async (id) => {
    const database = getDatabase();
    const query = 'SELECT * FROM pesticide WHERE id = ?';
    const [results] = await database.executeSql(query, [id]);

    if (results.rows.length === 0) {
      return null;
    }

    const row = results.rows.item(0);
    return {
      ...row,
      target_diseases: row.target_diseases ? JSON.parse(row.target_diseases) : [],
      precautions: row.precautions ? JSON.parse(row.precautions) : [],
    };
  },

  deleteAll: async () => {
    const database = getDatabase();
    const query = 'DELETE FROM pesticide';
    await database.executeSql(query);
    return true;
  },
};

export const regionDb = {
  insertOrReplace: async (region) => {
    const database = getDatabase();
    const query = `
      INSERT OR REPLACE INTO region (
        id, name, province, city, district,
        latitude_min, latitude_max, longitude_min, longitude_max,
        common_diseases, climate_zone, soil_type
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `;

    const params = [
      region.id || null,
      region.name || null,
      region.province || null,
      region.city || null,
      region.district || null,
      region.latitude_min || null,
      region.latitude_max || null,
      region.longitude_min || null,
      region.longitude_max || null,
      region.common_diseases ? JSON.stringify(region.common_diseases) : null,
      region.climate_zone || null,
      region.soil_type || null,
    ];

    await database.executeSql(query, params);
    return true;
  },

  findByCoords: async (latitude, longitude) => {
    const database = getDatabase();
    const query = `
      SELECT * FROM region 
      WHERE latitude_min <= ? AND latitude_max >= ? 
        AND longitude_min <= ? AND longitude_max >= ?
      LIMIT 1
    `;
    const [results] = await database.executeSql(query, [latitude, latitude, longitude, longitude]);

    if (results.rows.length === 0) {
      return null;
    }

    const row = results.rows.item(0);
    return {
      ...row,
      common_diseases: row.common_diseases ? JSON.parse(row.common_diseases) : [],
    };
  },

  getAll: async () => {
    const database = getDatabase();
    const query = 'SELECT * FROM region';
    const [results] = await database.executeSql(query);

    const regions = [];
    for (let i = 0; i < results.rows.length; i++) {
      const row = results.rows.item(i);
      regions.push({
        ...row,
        common_diseases: row.common_diseases ? JSON.parse(row.common_diseases) : [],
      });
    }
    return regions;
  },

  deleteAll: async () => {
    const database = getDatabase();
    const query = 'DELETE FROM region';
    await database.executeSql(query);
    return true;
  },
};

export const settingsDb = {
  get: async (key, defaultValue = null) => {
    const database = getDatabase();
    const query = 'SELECT value FROM settings WHERE key = ?';
    const [results] = await database.executeSql(query, [key]);

    if (results.rows.length === 0) {
      return defaultValue;
    }

    const value = results.rows.item(0).value;
    try {
      return JSON.parse(value);
    } catch {
      return value;
    }
  },

  set: async (key, value) => {
    const database = getDatabase();
    const now = new Date().toISOString();
    const serializedValue = typeof value === 'string' ? value : JSON.stringify(value);

    const query = `
      INSERT OR REPLACE INTO settings (key, value, updated_at)
      VALUES (?, ?, ?)
    `;

    await database.executeSql(query, [key, serializedValue, now]);
    return true;
  },

  delete: async (key) => {
    const database = getDatabase();
    const query = 'DELETE FROM settings WHERE key = ?';
    await database.executeSql(query, [key]);
    return true;
  },
};

export default {
  initDatabase,
  getDatabase,
  closeDatabase,
  diagnosis: diagnosisDb,
  pesticide: pesticideDb,
  region: regionDb,
  settings: settingsDb,
};
