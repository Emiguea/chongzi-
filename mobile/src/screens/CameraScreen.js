import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Image,
  Alert,
  ActivityIndicator,
  Dimensions,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useNavigation, useRoute } from '@react-navigation/native';
import Icon from 'react-native-vector-icons/MaterialIcons';
import { launchCamera, launchImageLibrary } from 'react-native-image-picker';
import Geolocation from 'react-native-geolocation-service';
import { check, request, PERMISSIONS, RESULTS } from 'react-native-permissions';
import NetInfo from '@react-native-community/netinfo';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { diagnosisApi } from '../services/api';
import { diagnosisDb, initDatabase } from '../storage/database';

const { width: SCREEN_WIDTH } = Dimensions.get('window');

const CameraScreen = () => {
  const navigation = useNavigation();
  const route = useRoute();
  const [capturedImage, setCapturedImage] = useState(null);
  const [loading, setLoading] = useState(false);
  const [location, setLocation] = useState(null);
  const [locationLoading, setLocationLoading] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [useEnhancement, setUseEnhancement] = useState(false);
  const [includeLocation, setIncludeLocation] = useState(true);

  useEffect(() => {
    const mode = route.params?.mode;
    if (mode === 'gallery') {
      pickFromGallery();
    }

    const unsubscribe = NetInfo.addEventListener((state) => {
      setIsOnline(state.isConnected ?? true);
    });

    initStorage();
    checkPermissions();

    return () => unsubscribe();
  }, []);

  const initStorage = async () => {
    try {
      await initDatabase();
    } catch (error) {
      console.log('Database init error:', error);
    }
  };

  const checkPermissions = async () => {
    const cameraPermission = Platform.OS === 'ios' 
      ? PERMISSIONS.IOS.CAMERA 
      : PERMISSIONS.ANDROID.CAMERA;
    
    const locationPermission = Platform.OS === 'ios'
      ? PERMISSIONS.IOS.LOCATION_WHEN_IN_USE
      : PERMISSIONS.ANDROID.ACCESS_FINE_LOCATION;

    const cameraResult = await check(cameraPermission);
    const locationResult = await check(locationPermission);

    if (cameraResult !== RESULTS.GRANTED) {
      await request(cameraPermission);
    }
    
    if (locationResult !== RESULTS.GRANTED) {
      await request(locationPermission);
    }
  };

  const getLocation = async () => {
    setLocationLoading(true);
    try {
      Geolocation.getCurrentPosition(
        (position) => {
          setLocation({
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
          });
          setLocationLoading(false);
        },
        (error) => {
          console.log('Location error:', error);
          setLocationLoading(false);
        },
        { enableHighAccuracy: true, timeout: 15000, maximumAge: 10000 }
      );
    } catch (error) {
      console.log('Location error:', error);
      setLocationLoading(false);
    }
  };

  const pickFromGallery = async () => {
    const options = {
      mediaType: 'photo',
      quality: 0.8,
      maxWidth: 1024,
      maxHeight: 1024,
      selectionLimit: 1,
    };

    try {
      const result = await launchImageLibrary(options);
      
      if (result.didCancel) {
        if (!capturedImage) {
          navigation.goBack();
        }
        return;
      }
      
      if (result.errorCode) {
        Alert.alert('错误', result.errorMessage || '选择图片失败');
        return;
      }
      
      if (result.assets && result.assets.length > 0) {
        const asset = result.assets[0];
        setCapturedImage({
          uri: asset.uri,
          width: asset.width,
          height: asset.height,
        });
        
        if (includeLocation) {
          await getLocation();
        }
      }
    } catch (error) {
      console.log('Gallery error:', error);
      Alert.alert('错误', '选择图片失败');
    }
  };

  const takePhoto = async () => {
    const options = {
      mediaType: 'photo',
      quality: 0.8,
      maxWidth: 1024,
      maxHeight: 1024,
      saveToPhotos: true,
      cameraType: 'back',
    };

    try {
      const result = await launchCamera(options);
      
      if (result.didCancel) {
        if (!capturedImage) {
          navigation.goBack();
        }
        return;
      }
      
      if (result.errorCode) {
        Alert.alert('错误', result.errorMessage || '拍照失败');
        return;
      }
      
      if (result.assets && result.assets.length > 0) {
        const asset = result.assets[0];
        setCapturedImage({
          uri: asset.uri,
          width: asset.width,
          height: asset.height,
        });
        
        if (includeLocation) {
          await getLocation();
        }
      }
    } catch (error) {
      console.log('Camera error:', error);
      Alert.alert('错误', '拍照失败');
    }
  };

  const performDiagnosis = async () => {
    if (!capturedImage) {
      Alert.alert('提示', '请先拍照或选择图片');
      return;
    }

    setLoading(true);

    try {
      const userId = await AsyncStorage.getItem('userId');
      
      if (isOnline) {
        const response = await diagnosisApi.identify(capturedImage.uri, {
          latitude: includeLocation ? location?.latitude : undefined,
          longitude: includeLocation ? location?.longitude : undefined,
          useEnhancement,
          userId,
          isOffline: false,
        });

        const diagnosisData = response.data;
        
        navigation.navigate('Diagnosis', {
          diagnosis: diagnosisData,
          imageUri: capturedImage.uri,
        });
      } else {
        const offlineDiagnosis = {
          user_id: userId,
          image_uri: capturedImage.uri,
          disease_name: '待云端识别',
          confidence: null,
          latitude: includeLocation ? location?.latitude : null,
          longitude: includeLocation ? location?.longitude : null,
          is_offline: true,
          created_at: new Date().toISOString(),
          is_synced: false,
        };

        const saved = await diagnosisDb.insert(offlineDiagnosis);

        Alert.alert(
          '离线诊断',
          '当前处于离线状态，诊断记录已保存，联网后将自动上传',
          [
            {
              text: '查看历史',
              onPress: () => navigation.navigate('History'),
            },
            {
              text: '返回首页',
              onPress: () => navigation.navigate('Home'),
              style: 'cancel',
            },
          ]
        );
      }
    } catch (error) {
      console.log('Diagnosis error:', error);
      
      if (isOnline) {
        Alert.alert('识别失败', error.message || '请稍后重试');
      } else {
        Alert.alert('保存失败', error.message || '请检查存储空间');
      }
    } finally {
      setLoading(false);
    }
  };

  const retakePhoto = () => {
    setCapturedImage(null);
    setLocation(null);
  };

  if (!capturedImage) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.cameraPlaceholder}>
          <Icon name="camera-alt" size={64} color="#9E9E9E" />
          <Text style={styles.placeholderText}>准备拍照</Text>
          <Text style={styles.placeholderSubtext}>请将植物叶片对准镜头</Text>
        </View>
        
        <View style={styles.cameraControls}>
          <TouchableOpacity style={styles.cancelButton} onPress={() => navigation.goBack()}>
            <Icon name="close" size={28} color="#fff" />
          </TouchableOpacity>
          
          <TouchableOpacity style={styles.captureButton} onPress={takePhoto}>
            <View style={styles.captureInner} />
          </TouchableOpacity>
          
          <TouchableOpacity style={styles.galleryButton} onPress={pickFromGallery}>
            <Icon name="photo-library" size={28} color="#fff" />
          </TouchableOpacity>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.previewHeader}>
        <TouchableOpacity style={styles.backButton} onPress={() => navigation.goBack()}>
          <Icon name="arrow-back" size={24} color="#fff" />
        </TouchableOpacity>
        <Text style={styles.previewTitle}>预览</Text>
        <View style={{ width: 48 }} />
      </View>

      <View style={styles.previewContainer}>
        <Image
          source={{ uri: capturedImage.uri }}
          style={styles.previewImage}
          resizeMode="contain"
        />
      </View>

      <View style={styles.optionsContainer}>
        <View style={styles.optionRow}>
          <TouchableOpacity
            style={[styles.optionButton, includeLocation && styles.optionButtonActive]}
            onPress={() => setIncludeLocation(!includeLocation)}
          >
            <Icon
              name={includeLocation ? 'gps-fixed' : 'gps-not-fixed'}
              size={20}
              color={includeLocation ? '#fff' : '#757575'}
            />
            <Text style={[styles.optionText, includeLocation && styles.optionTextActive]}>
              包含位置
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.optionButton, useEnhancement && styles.optionButtonActive]}
            onPress={() => setUseEnhancement(!useEnhancement)}
          >
            <Icon
              name="auto-fix-high"
              size={20}
              color={useEnhancement ? '#fff' : '#757575'}
            />
            <Text style={[styles.optionText, useEnhancement && styles.optionTextActive]}>
              图像增强
            </Text>
          </TouchableOpacity>
        </View>

        {includeLocation && (
          <View style={styles.locationInfo}>
            <Icon name="location-on" size={16} color="#4CAF50" />
            <Text style={styles.locationText}>
              {locationLoading 
                ? '获取位置中...' 
                : location 
                  ? `位置: ${location.latitude.toFixed(4)}°N, ${location.longitude.toFixed(4)}°E`
                  : '位置获取失败'
              }
            </Text>
          </View>
        )}
      </View>

      <View style={styles.actionContainer}>
        <TouchableOpacity style={styles.retakeButton} onPress={retakePhoto}>
          <Icon name="refresh" size={24} color="#757575" />
          <Text style={styles.retakeText}>重拍</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.analyzeButton, loading && styles.analyzeButtonDisabled]}
          onPress={performDiagnosis}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#fff" size="small" />
          ) : (
            <>
              <Icon name="search" size={24} color="#fff" />
              <Text style={styles.analyzeText}>
                {isOnline ? '开始识别' : '离线保存'}
              </Text>
            </>
          )}
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  cameraPlaceholder: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#212121',
  },
  placeholderText: {
    fontSize: 20,
    color: '#fff',
    marginTop: 16,
    fontWeight: '600',
  },
  placeholderSubtext: {
    fontSize: 14,
    color: '#9E9E9E',
    marginTop: 8,
  },
  cameraControls: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'center',
    paddingVertical: 24,
    paddingHorizontal: 32,
    backgroundColor: '#000',
  },
  cancelButton: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: 'rgba(255, 255, 255, 0.2)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  captureButton: {
    width: 72,
    height: 72,
    borderRadius: 36,
    backgroundColor: '#fff',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 4,
  },
  captureInner: {
    width: 60,
    height: 60,
    borderRadius: 30,
    backgroundColor: '#F44336',
  },
  galleryButton: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: 'rgba(255, 255, 255, 0.2)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  previewHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    zIndex: 10,
  },
  backButton: {
    width: 48,
    height: 48,
    justifyContent: 'center',
    alignItems: 'center',
  },
  previewTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#fff',
  },
  previewContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  previewImage: {
    width: SCREEN_WIDTH,
    height: '100%',
  },
  optionsContainer: {
    backgroundColor: '#fff',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    paddingTop: 20,
    paddingBottom: 8,
    paddingHorizontal: 16,
  },
  optionRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: 16,
  },
  optionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 20,
    backgroundColor: '#F5F5F5',
    gap: 6,
  },
  optionButtonActive: {
    backgroundColor: '#4CAF50',
  },
  optionText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#757575',
  },
  optionTextActive: {
    color: '#fff',
  },
  locationInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#E0E0E0',
    gap: 4,
  },
  locationText: {
    fontSize: 13,
    color: '#757575',
  },
  actionContainer: {
    flexDirection: 'row',
    padding: 16,
    backgroundColor: '#fff',
    gap: 16,
  },
  retakeButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    paddingHorizontal: 24,
    borderRadius: 12,
    backgroundColor: '#F5F5F5',
    gap: 8,
  },
  retakeText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#757575',
  },
  analyzeButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    paddingHorizontal: 24,
    borderRadius: 12,
    backgroundColor: '#4CAF50',
    gap: 8,
  },
  analyzeButtonDisabled: {
    backgroundColor: '#A5D6A7',
  },
  analyzeText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
});

export default CameraScreen;
