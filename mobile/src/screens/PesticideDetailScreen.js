import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRoute, useNavigation } from '@react-navigation/native';
import Icon from 'react-native-vector-icons/MaterialIcons';

const PesticideDetailScreen = () => {
  const route = useRoute();
  const navigation = useNavigation();
  const { pesticide } = route.params || {};

  if (!pesticide) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.errorContainer}>
          <Icon name="error" size={64} color="#F44336" />
          <Text style={styles.errorText}>农药数据不存在</Text>
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => navigation.goBack()}
          >
            <Text style={styles.backButtonText}>返回</Text>
          </TouchableOpacity>
        </View>
      </SafeAreaView>
    );
  }

  const InfoSection = ({ title, content, icon, color }) => (
    <View style={styles.infoSection}>
      <View style={styles.sectionHeader}>
        <View style={[styles.sectionIcon, { backgroundColor: color }]}>
          <Icon name={icon} size={20} color="#fff" />
        </View>
        <Text style={styles.sectionTitle}>{title}</Text>
      </View>
      <View style={styles.sectionContent}>
        {typeof content === 'string' ? (
          <Text style={styles.sectionText}>{content}</Text>
        ) : (
          content
        )}
      </View>
    </View>
  );

  const ListSection = ({ title, items, icon, color }) => (
    <View style={styles.infoSection}>
      <View style={styles.sectionHeader}>
        <View style={[styles.sectionIcon, { backgroundColor: color }]}>
          <Icon name={icon} size={20} color="#fff" />
        </View>
        <Text style={styles.sectionTitle}>{title}</Text>
      </View>
      <View style={styles.listContent}>
        {items?.length > 0 ? (
          items.map((item, index) => (
            <View key={index} style={styles.listItem}>
              <Icon name="check-circle" size={16} color="#4CAF50" />
              <Text style={styles.listItemText}>{item}</Text>
            </View>
          ))
        ) : (
          <Text style={styles.noDataText}>暂无相关信息</Text>
        )}
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView style={styles.scrollView}>
        <View style={styles.header}>
          <Text style={styles.pesticideName}>{pesticide.name}</Text>
          {pesticide.brand && (
            <Text style={styles.pesticideBrand}>品牌: {pesticide.brand}</Text>
          )}
          {pesticide.category && (
            <View style={styles.categoryBadge}>
              <Icon name="category" size={14} color="#4CAF50" />
              <Text style={styles.categoryText}>{pesticide.category}</Text>
            </View>
          )}
        </View>

        <InfoSection
          title="有效成分"
          content={pesticide.active_ingredient || '未知'}
          icon="science"
          color="#2196F3"
        />

        <InfoSection
          title="剂型规格"
          content={pesticide.concentration || '未知'}
          icon="inventory"
          color="#FF9800"
        />

        <ListSection
          title="防治对象"
          items={pesticide.target_diseases}
          icon="bug-report"
          color="#F44336"
        />

        <InfoSection
          title="使用方法"
          content={pesticide.usage_method || '请参考产品说明书'}
          icon="build"
          color="#4CAF50"
        />

        <InfoSection
          title="推荐用量"
          content={pesticide.dosage || '请参考产品说明书'}
          icon="opacity"
          color="#9C27B0"
        />

        <InfoSection
          title="安全间隔期"
          content={pesticide.safety_interval || '请参考产品说明书'}
          icon="timer"
          color="#009688"
        />

        <ListSection
          title="注意事项"
          items={pesticide.precautions}
          icon="warning"
          color="#FF5722"
        />

        <View style={styles.disclaimer}>
          <Icon name="info-outline" size={20} color="#757575" />
          <Text style={styles.disclaimerText}>
            以上信息仅供参考，具体使用方法请以产品说明书为准。
            使用农药时请严格遵守安全操作规程，做好个人防护。
          </Text>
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
  scrollView: {
    flex: 1,
  },
  header: {
    backgroundColor: '#fff',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  pesticideName: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#212121',
  },
  pesticideBrand: {
    fontSize: 14,
    color: '#757575',
    marginTop: 4,
  },
  categoryBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    marginTop: 12,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: '#E8F5E9',
    gap: 4,
  },
  categoryText: {
    fontSize: 13,
    fontWeight: '500',
    color: '#4CAF50',
  },
  infoSection: {
    marginTop: 16,
    paddingHorizontal: 16,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  sectionIcon: {
    width: 32,
    height: 32,
    borderRadius: 8,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 8,
  },
  sectionTitle: {
    fontSize: 15,
    fontWeight: '600',
    color: '#212121',
  },
  sectionContent: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 2,
  },
  sectionText: {
    fontSize: 14,
    color: '#212121',
    lineHeight: 22,
  },
  listContent: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 2,
  },
  listItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
    gap: 8,
  },
  listItemText: {
    flex: 1,
    fontSize: 14,
    color: '#212121',
    lineHeight: 20,
  },
  noDataText: {
    fontSize: 14,
    color: '#9E9E9E',
    textAlign: 'center',
    paddingVertical: 8,
  },
  disclaimer: {
    margin: 16,
    padding: 16,
    backgroundColor: '#FFF8E1',
    borderRadius: 12,
    flexDirection: 'row',
    gap: 8,
  },
  disclaimerText: {
    flex: 1,
    fontSize: 13,
    color: '#F57C00',
    lineHeight: 20,
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
  },
  errorText: {
    fontSize: 16,
    color: '#757575',
    marginTop: 16,
  },
  backButton: {
    marginTop: 24,
    paddingVertical: 12,
    paddingHorizontal: 32,
    backgroundColor: '#4CAF50',
    borderRadius: 8,
  },
  backButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  footerSpace: {
    height: 32,
  },
});

export default PesticideDetailScreen;
