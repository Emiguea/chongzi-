import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from '@react-navigation/native';
import Icon from 'react-native-vector-icons/MaterialIcons';
import NetInfo from '@react-native-community/netinfo';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { diagnosisDb, initDatabase } from '../storage/database';
import { syncApi, diagnosisApi } from '../services/api';

const SyncScreen = () => {
  const [isOnline, setIsOnline] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [stats, setStats] = useState({
    total: 0,
    unsynced: 0,
    offline: 0,
    pending_review: 0,
  });
  const [cloudStats, setCloudStats] = useState(null);

  useEffect(() => {
    const unsubscribe = NetInfo.addEventListener((state) => {
      setIsOnline(state.isConnected ?? true);
    });

    initStorage();

    return () => unsubscribe();
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadStats();
      loadCloudStats();
    }, [])
  );

  const initStorage = async () => {
    try {
      await initDatabase();
    } catch (error) {
      console.log('Database init error:', error);
    }
  };

  const loadStats = async () => {
    try {
      const localStats = await diagnosisDb.getStats();
      setStats(localStats);
    } catch (error) {
      console.log('Load stats error:', error);
    }
  };

  const loadCloudStats = async () => {
    if (!isOnline) return;

    try {
      const userId = await AsyncStorage.getItem('userId');
      const response = await syncApi.getSyncStatus(userId);
      setCloudStats(response.data);
    } catch (error) {
      console.log('Load cloud stats error:', error);
    }
  };

  const handleSync = async () => {
    if (!isOnline) {
      Alert.alert('提示', '当前处于离线状态，无法同步数据');
      return;
    }

    if (stats.unsynced === 0) {
      Alert.alert('提示', '没有需要同步的数据');
      return;
    }

    setSyncing(true);

    try {
      const unsyncedDiagnoses = await diagnosisDb.getUnsynced(100);
      
      if (unsyncedDiagnoses.length === 0) {
        Alert.alert('同步完成', '没有需要同步的数据');
        setSyncing(false);
        return;
      }

      const userId = await AsyncStorage.getItem('userId');
      
      const diagnosesToUpload = unsyncedDiagnoses.map((d) => ({
        ...d,
        offline_id: d.offline_id || d.id,
        created_at: d.created_at,
        pesticide_recommendation: d.pesticide_recommendation,
      }));

      const response = await syncApi.uploadOfflineDiagnoses(
        diagnosesToUpload,
        userId,
        'mobile_device'
      );

      const { success, failed } = response.data.results;

      for (const result of success) {
        await diagnosisDb.markAsSynced(result.offline_id, result.new_id);
      }

      await loadStats();
      await loadCloudStats();

      if (failed.length > 0) {
        Alert.alert(
          '同步完成',
          `成功同步 ${success.length} 条记录，${failed.length} 条失败`
        );
      } else {
        Alert.alert(
          '同步完成',
          `成功同步 ${success.length} 条诊断记录`
        );
      }
    } catch (error) {
      console.log('Sync error:', error);
      Alert.alert('同步失败', error.message || '请稍后重试');
    } finally {
      setSyncing(false);
    }
  };

  const handlePullUpdates = async () => {
    if (!isOnline) {
      Alert.alert('提示', '当前处于离线状态，无法拉取更新');
      return;
    }

    setSyncing(true);

    try {
      const userId = await AsyncStorage.getItem('userId');
      const lastSyncTime = await AsyncStorage.getItem('lastSyncTime');
      
      const response = await syncApi.pullUpdates(userId, lastSyncTime);
      const updates = response.data.updates;

      if (updates.length === 0) {
        Alert.alert('提示', '没有新的更新');
        setSyncing(false);
        return;
      }

      for (const update of updates) {
        const existing = await diagnosisDb.getByOfflineId(update.offline_id || update.id.toString());
        
        if (existing) {
          await diagnosisDb.update(existing.id, {
            cloud_review_status: update.cloud_review_status,
            cloud_review_comment: update.cloud_review_comment,
            synced_at: new Date().toISOString(),
          });
        }
      }

      await AsyncStorage.setItem('lastSyncTime', new Date().toISOString());
      await loadStats();

      Alert.alert('更新完成', `已拉取 ${updates.length} 条更新`);
    } catch (error) {
      console.log('Pull updates error:', error);
      Alert.alert('拉取失败', error.message || '请稍后重试');
    } finally {
      setSyncing(false);
    }
  };

  const StatCard = ({ icon, label, value, color, subtitle }) => (
    <View style={styles.statCard}>
      <View style={[styles.statIcon, { backgroundColor: color }]}>
        <Icon name={icon} size={24} color="#fff" />
      </View>
      <View style={styles.statInfo}>
        <Text style={styles.statValue}>{value}</Text>
        <Text style={styles.statLabel}>{label}</Text>
        {subtitle && <Text style={styles.statSubtitle}>{subtitle}</Text>}
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.networkStatus}>
        <View style={[styles.statusDot, isOnline ? styles.online : styles.offline]} />
        <Text style={[styles.statusText, isOnline ? styles.textOnline : styles.textOffline]}>
          {isOnline ? '网络已连接' : '当前离线'}
        </Text>
      </View>

      <ScrollView style={styles.scrollView}>
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>同步操作</Text>
          
          <View style={styles.actionButtons}>
            <TouchableOpacity
              style={[
                styles.actionButton,
                styles.syncButton,
                (!isOnline || syncing) && styles.buttonDisabled,
              ]}
              onPress={handleSync}
              disabled={!isOnline || syncing}
            >
              {syncing ? (
                <ActivityIndicator size="small" color="#fff" />
              ) : (
                <Icon name="cloud-upload" size={24} color="#fff" />
              )}
              <Text style={styles.actionButtonText}>
                {syncing ? '同步中...' : '上传同步'}
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[
                styles.actionButton,
                styles.pullButton,
                (!isOnline || syncing) && styles.buttonDisabled,
              ]}
              onPress={handlePullUpdates}
              disabled={!isOnline || syncing}
            >
              <Icon name="cloud-download" size={24} color="#fff" />
              <Text style={styles.actionButtonText}>拉取更新</Text>
            </TouchableOpacity>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>本地数据</Text>
          
          <View style={styles.statsGrid}>
            <StatCard
              icon="storage"
              label="总记录数"
              value={stats.total}
              color="#2196F3"
            />
            <StatCard
              icon="cloud-off"
              label="待同步"
              value={stats.unsynced}
              color="#FF9800"
              subtitle={stats.unsynced > 0 ? '点击上传同步' : '全部已同步'}
            />
            <StatCard
              icon="wifi-off"
              label="离线诊断"
              value={stats.offline}
              color="#9C27B0"
            />
            <StatCard
              icon="schedule"
              label="待复核"
              value={stats.pending_review}
              color="#F44336"
            />
          </View>
        </View>

        {cloudStats && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>云端数据</Text>
            
            <View style={styles.cloudStats}>
              <View style={styles.cloudStatItem}>
                <Text style={styles.cloudStatLabel}>总诊断数</Text>
                <Text style={styles.cloudStatValue}>
                  {cloudStats.statistics?.total_diagnoses || 0}
                </Text>
              </View>
              
              <View style={styles.cloudStatItem}>
                <Text style={styles.cloudStatLabel}>在线诊断</Text>
                <Text style={styles.cloudStatValue}>
                  {cloudStats.statistics?.online_diagnoses || 0}
                </Text>
              </View>
              
              <View style={styles.cloudStatItem}>
                <Text style={styles.cloudStatLabel}>待复核</Text>
                <Text style={styles.cloudStatValue}>
                  {cloudStats.statistics?.pending_review || 0}
                </Text>
              </View>
              
              <View style={styles.cloudStatItem}>
                <Text style={styles.cloudStatLabel}>已通过</Text>
                <Text style={styles.cloudStatValue}>
                  {cloudStats.statistics?.approved || 0}
                </Text>
              </View>
            </View>
          </View>
        )}

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>同步说明</Text>
          
          <View style={styles.infoCard}>
            <View style={styles.infoItem}>
              <Icon name="cloud-upload" size={20} color="#4CAF50" />
              <View style={styles.infoContent}>
                <Text style={styles.infoTitle}>上传同步</Text>
                <Text style={styles.infoText}>
                  将本地离线诊断记录上传到云端，包括图片、诊断结果和位置信息
                </Text>
              </View>
            </View>

            <View style={styles.infoItem}>
              <Icon name="cloud-download" size={20} color="#2196F3" />
              <View style={styles.infoContent}>
                <Text style={styles.infoTitle}>拉取更新</Text>
                <Text style={styles.infoText}>
                  从云端获取复核结果、专家意见等更新内容
                </Text>
              </View>
            </View>

            <View style={styles.infoItem}>
              <Icon name="shield" size={20} color="#FF9800" />
              <View style={styles.infoContent}>
                <Text style={styles.infoTitle}>数据安全</Text>
                <Text style={styles.infoText}>
                  本地数据仅在您的设备上存储，同步时会加密传输
                </Text>
              </View>
            </View>
          </View>
        </View>

        <View style={styles.footerSpace} />
      </ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  networkStatus: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
    gap: 8,
  },
  statusDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
  },
  online: {
    backgroundColor: '#4CAF50',
  },
  offline: {
    backgroundColor: '#F44336',
  },
  statusText: {
    fontSize: 14,
    fontWeight: '500',
  },
  textOnline: {
    color: '#4CAF50',
  },
  textOffline: {
    color: '#F44336',
  },
  scrollView: {
    flex: 1,
  },
  section: {
    marginTop: 24,
    paddingHorizontal: 16,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#212121',
    marginBottom: 12,
  },
  actionButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  actionButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 16,
    borderRadius: 12,
    gap: 8,
  },
  syncButton: {
    backgroundColor: '#4CAF50',
  },
  pullButton: {
    backgroundColor: '#2196F3',
  },
  buttonDisabled: {
    backgroundColor: '#BDBDBD',
  },
  actionButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginHorizontal: -6,
  },
  statCard: {
    width: '50%',
    paddingHorizontal: 6,
    marginBottom: 12,
  },
  statIcon: {
    width: 48,
    height: 48,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  statInfo: {
    flex: 1,
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#212121',
  },
  statLabel: {
    fontSize: 13,
    color: '#757575',
    marginTop: 2,
  },
  statSubtitle: {
    fontSize: 11,
    color: '#9E9E9E',
    marginTop: 2,
  },
  cloudStats: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  cloudStatItem: {
    width: '50%',
    paddingVertical: 8,
  },
  cloudStatLabel: {
    fontSize: 13,
    color: '#757575',
  },
  cloudStatValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#212121',
    marginTop: 4,
  },
  infoCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    gap: 16,
  },
  infoItem: {
    flexDirection: 'row',
    gap: 12,
  },
  infoContent: {
    flex: 1,
  },
  infoTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#212121',
  },
  infoText: {
    fontSize: 13,
    color: '#757575',
    marginTop: 4,
    lineHeight: 18,
  },
  footerSpace: {
    height: 32,
  },
});

export default SyncScreen;
