import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Image,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Icon from 'react-native-vector-icons/MaterialIcons';
import { useNavigation } from '@react-navigation/native';
import NetInfo from '@react-native-community/netinfo';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { diagnosisApi, syncApi } from '../services/api';
import { diagnosisDb, initDatabase } from '../storage/database';

const HomeScreen = () => {
  const navigation = useNavigation();
  const [isOnline, setIsOnline] = useState(true);
  const [stats, setStats] = useState({
    total: 0,
    unsynced: 0,
    offline: 0,
    pending_review: 0,
  });
  const [cloudStats, setCloudStats] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const unsubscribe = NetInfo.addEventListener((state) => {
      setIsOnline(state.isConnected ?? true);
    });

    initStorage();
    loadLocalStats();
    loadCloudStats();

    return () => unsubscribe();
  }, []);

  const initStorage = async () => {
    try {
      await initDatabase();
    } catch (error) {
      console.log('Database init error:', error);
    }
  };

  const loadLocalStats = async () => {
    try {
      const localStats = await diagnosisDb.getStats();
      setStats(localStats);
    } catch (error) {
      console.log('Error loading local stats:', error);
    }
  };

  const loadCloudStats = async () => {
    if (!isOnline) return;

    try {
      const userId = await AsyncStorage.getItem('userId');
      const response = await diagnosisApi.getStats(userId);
      setCloudStats(response.data);
    } catch (error) {
      console.log('Error loading cloud stats:', error);
    }
  };

  const handleTakePhoto = () => {
    navigation.navigate('Camera');
  };

  const handleChooseFromGallery = () => {
    navigation.navigate('Camera', { mode: 'gallery' });
  };

  const handleViewHistory = () => {
    navigation.navigate('History');
  };

  const handleSync = async () => {
    if (!isOnline) {
      Alert.alert('提示', '当前处于离线状态，无法同步数据');
      return;
    }

    setLoading(true);
    try {
      const unsyncedDiagnoses = await diagnosisDb.getUnsynced(100);
      
      if (unsyncedDiagnoses.length === 0) {
        Alert.alert('同步完成', '没有需要同步的数据');
        setLoading(false);
        return;
      }

      const userId = await AsyncStorage.getItem('userId');
      
      const diagnosesToUpload = unsyncedDiagnoses.map((d) => ({
        ...d,
        offline_id: d.offline_id || d.id,
        created_at: d.created_at,
      }));

      const response = await syncApi.uploadOfflineDiagnoses(
        diagnosesToUpload,
        userId,
        'mobile_device'
      );

      const { success } = response.data.results;

      for (const result of success) {
        await diagnosisDb.markAsSynced(result.offline_id, result.new_id);
      }

      await loadLocalStats();
      await loadCloudStats();

      Alert.alert(
        '同步完成',
        `成功同步 ${success.length} 条诊断记录`
      );
    } catch (error) {
      console.log('Sync error:', error);
      Alert.alert('同步失败', error.message || '请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Icon name="eco" size={28} color="#4CAF50" />
          <Text style={styles.headerTitle}>病虫害识别</Text>
        </View>
        <View style={styles.statusContainer}>
          <View style={[styles.statusDot, isOnline ? styles.online : styles.offline]} />
          <Text style={styles.statusText}>{isOnline ? '在线' : '离线'}</Text>
        </View>
      </View>

      <ScrollView style={styles.content}>
        <View style={styles.actionCard}>
          <Text style={styles.cardTitle}>开始诊断</Text>
          <Text style={styles.cardSubtitle}>
            拍摄或上传植物照片，AI 自动识别病虫害
          </Text>
          
          <View style={styles.actionButtons}>
            <TouchableOpacity style={styles.primaryButton} onPress={handleTakePhoto}>
              <Icon name="camera-alt" size={24} color="#fff" />
              <Text style={styles.buttonText}>拍照识别</Text>
            </TouchableOpacity>
            
            <TouchableOpacity style={styles.secondaryButton} onPress={handleChooseFromGallery}>
              <Icon name="photo-library" size={24} color="#4CAF50" />
              <Text style={styles.secondaryButtonText}>相册选择</Text>
            </TouchableOpacity>
          </View>
        </View>

        <View style={styles.statsCard}>
          <Text style={styles.cardTitle}>诊断统计</Text>
          
          <View style={styles.statsGrid}>
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{stats.total}</Text>
              <Text style={styles.statLabel}>总诊断</Text>
            </View>
            
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{stats.unsynced}</Text>
              <Text style={styles.statLabel}>待同步</Text>
            </View>
            
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{stats.offline}</Text>
              <Text style={styles.statLabel}>离线诊断</Text>
            </View>
            
            <View style={styles.statItem}>
              <Text style={styles.statValue}>{stats.pending_review}</Text>
              <Text style={styles.statLabel}>待复核</Text>
            </View>
          </View>

          <View style={styles.statsActions}>
            <TouchableOpacity style={styles.statsButton} onPress={handleViewHistory}>
              <Icon name="history" size={18} color="#4CAF50" />
              <Text style={styles.statsButtonText}>查看历史</Text>
            </TouchableOpacity>
            
            {stats.unsynced > 0 && (
              <TouchableOpacity 
                style={[styles.statsButton, styles.syncButton]} 
                onPress={handleSync}
                disabled={loading || !isOnline}
              >
                <Icon name="sync" size={18} color="#fff" />
                <Text style={styles.syncButtonText}>
                  {loading ? '同步中...' : `同步 ${stats.unsynced} 条`}
                </Text>
              </TouchableOpacity>
            )}
          </View>
        </View>

        <View style={styles.featuresCard}>
          <Text style={styles.cardTitle}>系统功能</Text>
          
          <View style={styles.featureList}>
            <View style={styles.featureItem}>
              <View style={[styles.featureIcon, { backgroundColor: '#E3F2FD' }]}>
                <Icon name="visibility" size={24} color="#2196F3" />
              </View>
              <View style={styles.featureContent}>
                <Text style={styles.featureTitle}>AI 智能识别</Text>
                <Text style={styles.featureDesc}>基于 ResNet 深度学习模型</Text>
              </View>
            </View>
            
            <View style={styles.featureItem}>
              <View style={[styles.featureIcon, { backgroundColor: '#FFF3E0' }]}>
                <Icon name="gps-fixed" size={24} color="#FF9800" />
              </View>
              <View style={styles.featureContent}>
                <Text style={styles.featureTitle}>GPS 区域匹配</Text>
                <Text style={styles.featureDesc}>根据位置推荐区域常见病害</Text>
              </View>
            </View>
            
            <View style={styles.featureItem}>
              <View style={[styles.featureIcon, { backgroundColor: '#E8F5E9' }]}>
                <Icon name="local-pharmacy" size={24} color="#4CAF50" />
              </View>
              <View style={styles.featureContent}>
                <Text style={styles.featureTitle}>精准用药推荐</Text>
                <Text style={styles.featureDesc}>根据病害类型推荐用药方案</Text>
              </View>
            </View>
            
            <View style={styles.featureItem}>
              <View style={[styles.featureIcon, { backgroundColor: '#F3E5F5' }]}>
                <Icon name="cloud-off" size={24} color="#9C27B0" />
              </View>
              <View style={styles.featureContent}>
                <Text style={styles.featureTitle}>离线识别</Text>
                <Text style={styles.featureDesc}>无网络也可使用本地模型</Text>
              </View>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  headerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#212121',
    marginLeft: 8,
  },
  statusContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 4,
  },
  online: {
    backgroundColor: '#4CAF50',
  },
  offline: {
    backgroundColor: '#F44336',
  },
  statusText: {
    fontSize: 14,
    color: '#757575',
  },
  content: {
    flex: 1,
    padding: 16,
  },
  actionCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#212121',
    marginBottom: 8,
  },
  cardSubtitle: {
    fontSize: 14,
    color: '#757575',
    marginBottom: 20,
    lineHeight: 20,
  },
  actionButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  primaryButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#4CAF50',
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderRadius: 12,
    gap: 8,
  },
  buttonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  secondaryButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#E8F5E9',
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#4CAF50',
    gap: 8,
  },
  secondaryButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#4CAF50',
  },
  statsCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginHorizontal: -8,
    marginTop: 8,
  },
  statItem: {
    width: '25%',
    alignItems: 'center',
    paddingVertical: 8,
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  statLabel: {
    fontSize: 12,
    color: '#757575',
    marginTop: 4,
  },
  statsActions: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#E0E0E0',
  },
  statsButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: '#E8F5E9',
    gap: 6,
  },
  statsButtonText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#4CAF50',
  },
  syncButton: {
    backgroundColor: '#4CAF50',
  },
  syncButtonText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#fff',
  },
  featuresCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    marginBottom: 24,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  featureList: {
    marginTop: 12,
    gap: 16,
  },
  featureItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  featureIcon: {
    width: 48,
    height: 48,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  featureContent: {
    flex: 1,
  },
  featureTitle: {
    fontSize: 15,
    fontWeight: '600',
    color: '#212121',
  },
  featureDesc: {
    fontSize: 13,
    color: '#757575',
    marginTop: 2,
  },
});

export default HomeScreen;
