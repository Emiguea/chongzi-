import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Switch,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Icon from 'react-native-vector-icons/MaterialIcons';
import AsyncStorage from '@react-native-async-storage/async-storage';

const SettingsScreen = () => {
  const [settings, setSettings] = useState({
    autoSync: true,
    includeLocation: true,
    useImageEnhancement: false,
    confidenceThreshold: 0.6,
    notificationEnabled: true,
    offlineMode: false,
  });

  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const savedSettings = await AsyncStorage.getItem('appSettings');
      if (savedSettings) {
        setSettings(JSON.parse(savedSettings));
      }
    } catch (error) {
      console.log('Load settings error:', error);
    }
  };

  const saveSettings = async (newSettings) => {
    try {
      await AsyncStorage.setItem('appSettings', JSON.stringify(newSettings));
      setSettings(newSettings);
    } catch (error) {
      console.log('Save settings error:', error);
      Alert.alert('保存失败', error.message);
    }
  };

  const handleToggle = (key, value) => {
    const newSettings = { ...settings, [key]: value };
    saveSettings(newSettings);
  };

  const handleClearCache = () => {
    Alert.alert(
      '清除缓存',
      '确定要清除应用缓存吗？这将删除所有本地图片和临时数据。',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '确定',
          style: 'destructive',
          onPress: async () => {
            try {
              setLoading(true);
              await AsyncStorage.removeItem('appSettings');
              Alert.alert('清除成功', '缓存已清除');
              loadSettings();
            } catch (error) {
              console.log('Clear cache error:', error);
              Alert.alert('清除失败', error.message);
            } finally {
              setLoading(false);
            }
          },
        },
      ]
    );
  };

  const handleResetSettings = () => {
    Alert.alert(
      '重置设置',
      '确定要将所有设置恢复为默认值吗？',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '确定',
          style: 'destructive',
          onPress: () => {
            const defaultSettings = {
              autoSync: true,
              includeLocation: true,
              useImageEnhancement: false,
              confidenceThreshold: 0.6,
              notificationEnabled: true,
              offlineMode: false,
            };
            saveSettings(defaultSettings);
          },
        },
      ]
    );
  };

  const getThresholdLabel = () => {
    const threshold = settings.confidenceThreshold * 100;
    return `${threshold.toFixed(0)}%`;
  };

  const SettingItem = ({ icon, title, subtitle, value, onToggle, showArrow, onPress }) => (
    <TouchableOpacity
      style={styles.settingItem}
      onPress={onPress}
      disabled={onToggle !== undefined}
    >
      <View style={styles.settingLeft}>
        <View style={[styles.iconContainer, { backgroundColor: '#E8F5E9' }]}>
          <Icon name={icon} size={22} color="#4CAF50" />
        </View>
        <View style={styles.settingContent}>
          <Text style={styles.settingTitle}>{title}</Text>
          {subtitle && <Text style={styles.settingSubtitle}>{subtitle}</Text>}
        </View>
      </View>
      {onToggle !== undefined ? (
        <Switch
          value={value}
          onValueChange={onToggle}
          trackColor={{ false: '#BDBDBD', true: '#A5D6A7' }}
          thumbColor={value ? '#4CAF50' : '#f4f3f4'}
        />
      ) : showArrow ? (
        <Icon name="chevron-right" size={24} color="#BDBDBD" />
      ) : null}
    </TouchableOpacity>
  );

  const SettingSection = ({ title, children }) => (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>{title}</Text>
      <View style={styles.sectionContent}>{children}</View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView style={styles.scrollView}>
        <SettingSection title="识别设置">
          <SettingItem
            icon="gps-fixed"
            title="包含位置信息"
            subtitle="识别时自动获取GPS位置，匹配区域病害数据库"
            value={settings.includeLocation}
            onToggle={(value) => handleToggle('includeLocation', value)}
          />
          <SettingItem
            icon="auto-fix-high"
            title="图像增强"
            subtitle="识别前自动增强图像质量，提高识别准确率"
            value={settings.useImageEnhancement}
            onToggle={(value) => handleToggle('useImageEnhancement', value)}
          />
          <SettingItem
            icon="filter-list"
            title={`置信度阈值: ${getThresholdLabel()}`}
            subtitle="低于此值的识别结果将标记为低置信度"
            showArrow
            onPress={() => {}}
          />
        </SettingSection>

        <SettingSection title="同步设置">
          <SettingItem
            icon="sync"
            title="自动同步"
            subtitle="联网时自动同步离线诊断记录到云端"
            value={settings.autoSync}
            onToggle={(value) => handleToggle('autoSync', value)}
          />
          <SettingItem
            icon="cloud-off"
            title="离线模式"
            subtitle="仅使用本地功能，不连接云端服务"
            value={settings.offlineMode}
            onToggle={(value) => handleToggle('offlineMode', value)}
          />
        </SettingSection>

        <SettingSection title="通知设置">
          <SettingItem
            icon="notifications"
            title="推送通知"
            subtitle="接收诊断结果、云端复核等通知"
            value={settings.notificationEnabled}
            onToggle={(value) => handleToggle('notificationEnabled', value)}
          />
        </SettingSection>

        <SettingSection title="数据管理">
          <SettingItem
            icon="cloud-upload"
            title="云端同步状态"
            subtitle="查看待同步和已同步的诊断记录"
            showArrow
            onPress={() => {
              Alert.alert('提示', '请前往诊断历史页面查看同步状态');
            }}
          />
          <SettingItem
            icon="delete-sweep"
            title="清除缓存"
            subtitle="清除本地图片缓存和临时数据"
            showArrow
            onPress={handleClearCache}
          />
          <SettingItem
            icon="settings-backup-restore"
            title="重置设置"
            subtitle="将所有设置恢复为默认值"
            showArrow
            onPress={handleResetSettings}
          />
        </SettingSection>

        <SettingSection title="关于">
          <SettingItem
            icon="info"
            title="版本信息"
            subtitle="Chongzi Pest Detection v1.0.0"
            showArrow
            onPress={() => {}}
          />
          <SettingItem
            icon="description"
            title="使用说明"
            subtitle="查看应用功能介绍和使用指南"
            showArrow
            onPress={() => {}}
          />
          <SettingItem
            icon="privacy-policy"
            title="隐私政策"
            subtitle="查看数据收集和使用政策"
            showArrow
            onPress={() => {}}
          />
          <SettingItem
            icon="gavel"
            title="用户协议"
            subtitle="查看服务条款和使用协议"
            showArrow
            onPress={() => {}}
          />
        </SettingSection>

        <View style={styles.footer}>
          <Text style={styles.footerText}>
            病虫害识别系统 - 基于AI的智能农业助手
          </Text>
          <Text style={styles.footerVersion}>v1.0.0</Text>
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
  scrollView: {
    flex: 1,
  },
  section: {
    marginTop: 24,
    paddingHorizontal: 16,
  },
  sectionTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#757575',
    marginBottom: 8,
    paddingHorizontal: 4,
  },
  sectionContent: {
    backgroundColor: '#fff',
    borderRadius: 12,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 2,
  },
  settingItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  settingLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  iconContainer: {
    width: 40,
    height: 40,
    borderRadius: 10,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  settingContent: {
    flex: 1,
  },
  settingTitle: {
    fontSize: 15,
    fontWeight: '500',
    color: '#212121',
  },
  settingSubtitle: {
    fontSize: 13,
    color: '#757575',
    marginTop: 2,
    lineHeight: 18,
  },
  footer: {
    alignItems: 'center',
    paddingVertical: 40,
    paddingHorizontal: 16,
  },
  footerText: {
    fontSize: 14,
    color: '#9E9E9E',
  },
  footerVersion: {
    fontSize: 12,
    color: '#BDBDBD',
    marginTop: 4,
  },
});

export default SettingsScreen;
