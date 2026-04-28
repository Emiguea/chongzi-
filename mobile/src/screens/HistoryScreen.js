import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  Image,
  RefreshControl,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useNavigation, useFocusEffect } from '@react-navigation/native';
import Icon from 'react-native-vector-icons/MaterialIcons';

import { diagnosisDb, initDatabase } from '../storage/database';
import { diagnosisApi } from '../services/api';
import NetInfo from '@react-native-community/netinfo';

const HistoryScreen = () => {
  const navigation = useNavigation();
  const [diagnoses, setDiagnoses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [isOnline, setIsOnline] = useState(true);
  const [viewMode, setViewMode] = useState('local');
  const [offset, setOffset] = useState(0);
  const LIMIT = 20;

  useEffect(() => {
    const unsubscribe = NetInfo.addEventListener((state) => {
      setIsOnline(state.isConnected ?? true);
    });

    initStorage();
    loadDiagnoses(true);

    return () => unsubscribe();
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadDiagnoses(true);
    }, [])
  );

  const initStorage = async () => {
    try {
      await initDatabase();
    } catch (error) {
      console.log('Database init error:', error);
    }
  };

  const loadDiagnoses = async (isRefresh = false) => {
    if (isRefresh) {
      setLoading(true);
      setOffset(0);
      setHasMore(true);
    } else {
      if (loadingMore || !hasMore) return;
      setLoadingMore(true);
    }

    try {
      let newDiagnoses = [];

      if (viewMode === 'local') {
        newDiagnoses = await diagnosisDb.getAll(LIMIT, isRefresh ? 0 : offset);
        
        if (newDiagnoses.length < LIMIT) {
          setHasMore(false);
        }
      } else if (isOnline) {
        try {
          const response = await diagnosisApi.getHistory(null, LIMIT, isRefresh ? 0 : offset);
          newDiagnoses = response.data.diagnoses;
          
          if (newDiagnoses.length < LIMIT) {
            setHasMore(false);
          }
        } catch (error) {
          console.log('Cloud load error:', error);
          newDiagnoses = [];
        }
      }

      if (isRefresh) {
        setDiagnoses(newDiagnoses);
      } else {
        setDiagnoses((prev) => [...prev, ...newDiagnoses]);
      }

      setOffset(isRefresh ? LIMIT : offset + LIMIT);
    } catch (error) {
      console.log('Load diagnoses error:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
      setLoadingMore(false);
    }
  };

  const handleRefresh = () => {
    setRefreshing(true);
    loadDiagnoses(true);
  };

  const handleLoadMore = () => {
    if (hasMore && !loadingMore) {
      loadDiagnoses(false);
    }
  };

  const handleViewDiagnosis = (item) => {
    if (item.is_offline && item.is_synced === false) {
      Alert.alert(
        '离线诊断',
        '该诊断为离线记录，待同步后可查看详细结果'
      );
      return;
    }

    navigation.navigate('Diagnosis', {
      diagnosis: item,
      imageUri: item.image_uri || item.image_path,
    });
  };

  const handleDelete = (item) => {
    Alert.alert(
      '确认删除',
      '确定要删除这条诊断记录吗？',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '删除',
          style: 'destructive',
          onPress: async () => {
            try {
              await diagnosisDb.delete(item.id);
              setDiagnoses((prev) => prev.filter((d) => d.id !== item.id));
            } catch (error) {
              console.log('Delete error:', error);
              Alert.alert('删除失败', error.message);
            }
          },
        },
      ]
    );
  };

  const getStatusBadge = (item) => {
    if (item.is_offline && item.is_synced === 0) {
      return (
        <View style={[styles.statusBadge, styles.offlineBadge]}>
          <Icon name="cloud-off" size={12} color="#fff" />
          <Text style={styles.statusBadgeText}>待同步</Text>
        </View>
      );
    }

    if (item.cloud_review_status === 'pending') {
      return (
        <View style={[styles.statusBadge, styles.pendingBadge]}>
          <Icon name="schedule" size={12} color="#fff" />
          <Text style={styles.statusBadgeText}>待复核</Text>
        </View>
      );
    }

    if (item.cloud_review_status === 'approved') {
      return (
        <View style={[styles.statusBadge, styles.approvedBadge]}>
          <Icon name="check-circle" size={12} color="#fff" />
          <Text style={styles.statusBadgeText}>已通过</Text>
        </View>
      );
    }

    if (item.cloud_review_status === 'rejected') {
      return (
        <View style={[styles.statusBadge, styles.rejectedBadge]}>
          <Icon name="cancel" size={12} color="#fff" />
          <Text style={styles.statusBadgeText}>已驳回</Text>
        </View>
      );
    }

    return null;
  };

  const renderItem = ({ item, index }) => {
    const imageUri = item.image_uri || item.image_path;
    const confidence = item.confidence || 0;
    const confidencePercent = (confidence * 100).toFixed(1);

    return (
      <TouchableOpacity
        style={styles.diagnosisCard}
        onPress={() => handleViewDiagnosis(item)}
        activeOpacity={0.7}
      >
        <View style={styles.cardContent}>
          <View style={styles.imageContainer}>
            {imageUri ? (
              <Image
                source={{ uri: imageUri }}
                style={styles.thumbnail}
                resizeMode="cover"
              />
            ) : (
              <View style={styles.placeholderImage}>
                <Icon name="image" size={24} color="#9E9E9E" />
              </View>
            )}
          </View>

          <View style={styles.infoContainer}>
            <View style={styles.infoHeader}>
              <Text style={styles.diseaseName} numberOfLines={1}>
                {item.disease_name || '未知病害'}
              </Text>
              {getStatusBadge(item)}
            </View>

            <View style={styles.confidenceRow}>
              <Text style={styles.confidenceLabel}>置信度:</Text>
              <Text style={[
                styles.confidenceValue,
                { color: confidence >= 0.8 ? '#4CAF50' : confidence >= 0.6 ? '#FF9800' : '#F44336' }
              ]}>
                {confidencePercent}%
              </Text>
            </View>

            <View style={styles.metaRow}>
              <Icon name="access-time" size={12} color="#9E9E9E" />
              <Text style={styles.metaText}>
                {item.created_at 
                  ? new Date(item.created_at).toLocaleString('zh-CN', {
                      year: 'numeric',
                      month: '2-digit',
                      day: '2-digit',
                      hour: '2-digit',
                      minute: '2-digit',
                    })
                  : '未知时间'
                }
              </Text>
            </View>

            {item.location_name && (
              <View style={styles.metaRow}>
                <Icon name="location-on" size={12} color="#9E9E9E" />
                <Text style={styles.metaText} numberOfLines={1}>
                  {item.location_name}
                </Text>
              </View>
            )}
          </View>

          <TouchableOpacity
            style={styles.moreButton}
            onPress={() => handleDelete(item)}
          >
            <Icon name="more-vert" size={20} color="#757575" />
          </TouchableOpacity>
        </View>
      </TouchableOpacity>
    );
  };

  const renderEmpty = () => {
    if (loading) {
      return (
        <View style={styles.emptyContainer}>
          <ActivityIndicator size="large" color="#4CAF50" />
          <Text style={styles.emptyText}>加载中...</Text>
        </View>
      );
    }

    return (
      <View style={styles.emptyContainer}>
        <Icon name="history" size={64} color="#E0E0E0" />
        <Text style={styles.emptyTitle}>暂无诊断记录</Text>
        <Text style={styles.emptyText}>
          {viewMode === 'local' 
            ? '开始拍照识别以创建第一条诊断记录'
            : '云端暂无诊断记录'
          }
        </Text>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => navigation.navigate('Camera')}
        >
          <Text style={styles.actionButtonText}>开始诊断</Text>
        </TouchableOpacity>
      </View>
    );
  };

  const renderFooter = () => {
    if (!loadingMore) return null;

    return (
      <View style={styles.footerContainer}>
        <ActivityIndicator size="small" color="#4CAF50" />
        <Text style={styles.footerText}>加载更多...</Text>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View style={styles.modeTabs}>
          <TouchableOpacity
            style={[styles.modeTab, viewMode === 'local' && styles.modeTabActive]}
            onPress={() => {
              setViewMode('local');
              loadDiagnoses(true);
            }}
          >
            <Icon
              name="smartphone"
              size={18}
              color={viewMode === 'local' ? '#4CAF50' : '#757575'}
            />
            <Text style={[
              styles.modeTabText,
              viewMode === 'local' && styles.modeTabTextActive,
            ]}>
              本地记录
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.modeTab, viewMode === 'cloud' && styles.modeTabActive]}
            onPress={() => {
              if (isOnline) {
                setViewMode('cloud');
                loadDiagnoses(true);
              } else {
                Alert.alert('提示', '当前处于离线状态，无法查看云端记录');
              }
            }}
          >
            <Icon
              name="cloud"
              size={18}
              color={viewMode === 'cloud' ? '#4CAF50' : '#757575'}
            />
            <Text style={[
              styles.modeTabText,
              viewMode === 'cloud' && styles.modeTabTextActive,
            ]}>
              云端记录
            </Text>
          </TouchableOpacity>
        </View>
      </View>

      <FlatList
        data={diagnoses}
        keyExtractor={(item, index) => item.id?.toString() || `item_${index}`}
        renderItem={renderItem}
        contentContainerStyle={styles.listContent}
        ListEmptyComponent={renderEmpty}
        ListFooterComponent={renderFooter}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={handleRefresh}
            colors={['#4CAF50']}
          />
        }
        onEndReached={handleLoadMore}
        onEndReachedThreshold={0.5}
      />
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  header: {
    backgroundColor: '#fff',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  modeTabs: {
    flexDirection: 'row',
    gap: 8,
  },
  modeTab: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: '#F5F5F5',
    gap: 6,
  },
  modeTabActive: {
    backgroundColor: '#E8F5E9',
  },
  modeTabText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#757575',
  },
  modeTabTextActive: {
    color: '#4CAF50',
  },
  listContent: {
    flexGrow: 1,
    padding: 16,
  },
  diagnosisCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.08,
    shadowRadius: 4,
    elevation: 2,
  },
  cardContent: {
    flexDirection: 'row',
    padding: 12,
    alignItems: 'flex-start',
  },
  imageContainer: {
    width: 80,
    height: 80,
    borderRadius: 8,
    overflow: 'hidden',
    backgroundColor: '#F5F5F5',
  },
  thumbnail: {
    width: '100%',
    height: '100%',
  },
  placeholderImage: {
    width: '100%',
    height: '100%',
    justifyContent: 'center',
    alignItems: 'center',
  },
  infoContainer: {
    flex: 1,
    marginLeft: 12,
    gap: 4,
  },
  infoHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  diseaseName: {
    flex: 1,
    fontSize: 15,
    fontWeight: '600',
    color: '#212121',
    marginRight: 8,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
    gap: 4,
  },
  offlineBadge: {
    backgroundColor: '#FF9800',
  },
  pendingBadge: {
    backgroundColor: '#2196F3',
  },
  approvedBadge: {
    backgroundColor: '#4CAF50',
  },
  rejectedBadge: {
    backgroundColor: '#F44336',
  },
  statusBadgeText: {
    fontSize: 11,
    fontWeight: '500',
    color: '#fff',
  },
  confidenceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  confidenceLabel: {
    fontSize: 13,
    color: '#757575',
  },
  confidenceValue: {
    fontSize: 13,
    fontWeight: '600',
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  metaText: {
    fontSize: 12,
    color: '#9E9E9E',
  },
  moreButton: {
    padding: 4,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 80,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#212121',
    marginTop: 16,
  },
  emptyText: {
    fontSize: 14,
    color: '#757575',
    marginTop: 8,
    textAlign: 'center',
  },
  actionButton: {
    marginTop: 24,
    paddingVertical: 12,
    paddingHorizontal: 32,
    backgroundColor: '#4CAF50',
    borderRadius: 8,
  },
  actionButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  footerContainer: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 20,
    gap: 8,
  },
  footerText: {
    fontSize: 14,
    color: '#757575',
  },
});

export default HistoryScreen;
