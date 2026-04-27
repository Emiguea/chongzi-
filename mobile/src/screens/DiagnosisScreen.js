import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Image,
  TouchableOpacity,
  Alert,
  TextInput,
  ActivityIndicator,
} from 'react-native';

import { diagnosisDb, initDatabase } from '../storage/database';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRoute, useNavigation } from '@react-navigation/native';
import Icon from 'react-native-vector-icons/MaterialIcons';

const DiagnosisScreen = () => {
  const route = useRoute();
  const navigation = useNavigation();
  const [showAllPredictions, setShowAllPredictions] = useState(false);
  const [showPesticideDetails, setShowPesticideDetails] = useState(false);
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);

  const { diagnosis, imageUri } = route.params || {};

  useEffect(() => {
    initStorage();
    loadExistingNotes();
  }, []);

  const initStorage = async () => {
    try {
      await initDatabase();
    } catch (error) {
      console.log('Database init error:', error);
    }
  };

  const loadExistingNotes = async () => {
    if (diagnosis?.diagnosis_id) {
      try {
        const existing = await diagnosisDb.getById(diagnosis.diagnosis_id);
        if (existing?.notes) {
          setNotes(existing.notes);
        }
      } catch (error) {
        console.log('Load notes error:', error);
      }
    }
  };
  
  if (!diagnosis) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.errorContainer}>
          <Icon name="error" size={64} color="#F44336" />
          <Text style={styles.errorText}>诊断数据不存在</Text>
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

  const topPrediction = diagnosis.top_prediction;
  const allPredictions = diagnosis.all_predictions || [];
  const confidenceThreshold = diagnosis.confidence_threshold || 0.6;
  const pesticideRec = diagnosis.pesticide_recommendation;
  const regionInfo = diagnosis.location?.region_info;

  const isConfident = topPrediction && topPrediction.confidence >= confidenceThreshold;
  const isHealthy = topPrediction?.is_healthy;

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.8) return '#4CAF50';
    if (confidence >= 0.6) return '#FF9800';
    return '#F44336';
  };

  const getConfidenceLabel = (confidence) => {
    if (confidence >= 0.8) return '高置信度';
    if (confidence >= 0.6) return '中等置信度';
    return '低置信度';
  };

  const handleViewPesticideDetail = (pesticide) => {
    navigation.navigate('PesticideDetail', { pesticide });
  };

  const handleSaveNotes = async () => {
    if (saving) return;

    setSaving(true);
    try {
      const diagnosisId = diagnosis?.diagnosis_id;
      
      if (!diagnosisId) {
        Alert.alert('保存失败', '诊断ID不存在，无法保存备注');
        return;
      }

      const success = await diagnosisDb.update(diagnosisId, {
        notes: notes.trim() || null,
      });

      if (success) {
        Alert.alert('保存成功', '备注已保存');
      } else {
        Alert.alert('保存失败', '找不到对应的诊断记录');
      }
    } catch (error) {
      console.log('Save notes error:', error);
      Alert.alert(
        '保存失败',
        error.message || '保存备注时出错，请稍后重试'
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView style={styles.scrollView}>
        <View style={styles.imageSection}>
          {imageUri ? (
            <Image
              source={{ uri: imageUri }}
              style={styles.diagnosisImage}
              resizeMode="cover"
            />
          ) : (
            <View style={styles.imagePlaceholder}>
              <Icon name="image" size={48} color="#9E9E9E" />
            </View>
          )}
        </View>

        <View style={styles.resultSection}>
          <View style={styles.statusHeader}>
            <View style={[
              styles.statusBadge,
              isHealthy ? styles.healthyBadge : (isConfident ? styles.confidentBadge : styles.warningBadge)
            ]}>
              <Icon
                name={isHealthy ? 'check-circle' : (isConfident ? 'info' : 'warning')}
                size={20}
                color="#fff"
              />
              <Text style={styles.statusBadgeText}>
                {isHealthy ? '植株健康' : (isConfident ? '识别完成' : '需进一步确认')}
              </Text>
            </View>
          </View>

          <View style={styles.diseaseCard}>
            <Text style={styles.sectionTitle}>识别结果</Text>
            
            <View style={styles.diseaseNameRow}>
              <Text style={styles.diseaseName}>
                {topPrediction?.disease_name || '未知'}
              </Text>
            </View>

            <View style={styles.confidenceRow}>
              <View style={[
                styles.confidenceIndicator,
                { backgroundColor: getConfidenceColor(topPrediction?.confidence || 0) }
              ]}>
                <View 
                  style={[
                    styles.confidenceFill,
                    { 
                      width: `${(topPrediction?.confidence || 0) * 100}%`,
                      backgroundColor: getConfidenceColor(topPrediction?.confidence || 0)
                    }
                  ]}
                />
              </View>
              <View style={styles.confidenceInfo}>
                <Text style={styles.confidenceValue}>
                  {((topPrediction?.confidence || 0) * 100).toFixed(1)}%
                </Text>
                <Text style={[
                  styles.confidenceLabel,
                  { color: getConfidenceColor(topPrediction?.confidence || 0) }
                ]}>
                  {getConfidenceLabel(topPrediction?.confidence || 0)}
                </Text>
              </View>
            </View>

            <View style={styles.metaInfo}>
              <View style={styles.metaItem}>
                <Icon name="access-time" size={16} color="#757575" />
                <Text style={styles.metaText}>
                  {diagnosis.timestamp ? new Date(diagnosis.timestamp).toLocaleString() : '未知时间'}
                </Text>
              </View>
              
              {diagnosis.is_offline && (
                <View style={styles.metaItem}>
                  <Icon name="cloud-off" size={16} color="#FF9800" />
                  <Text style={[styles.metaText, styles.offlineText]}>离线诊断</Text>
                </View>
              )}
            </View>
          </View>

          {allPredictions.length > 1 && (
            <View style={styles.predictionsCard}>
              <TouchableOpacity
                style={styles.predictionsHeader}
                onPress={() => setShowAllPredictions(!showAllPredictions)}
              >
                <Text style={styles.sectionTitle}>其他可能</Text>
                <Icon
                  name={showAllPredictions ? 'expand-less' : 'expand-more'}
                  size={24}
                  color="#757575"
                />
              </TouchableOpacity>
              
              {showAllPredictions && (
                <View style={styles.predictionsList}>
                  {allPredictions.slice(1).map((pred, index) => (
                    <View key={index} style={styles.predictionItem}>
                      <View style={styles.predictionLeft}>
                        <Text style={styles.predictionRank}>{index + 2}</Text>
                        <View>
                          <Text style={styles.predictionName}>{pred.disease_name}</Text>
                          <Text style={styles.predictionLabel}>{pred.label}</Text>
                        </View>
                      </View>
                      <View style={styles.predictionRight}>
                        <Text style={[
                          styles.predictionConfidence,
                          { color: getConfidenceColor(pred.confidence) }
                        ]}>
                          {(pred.confidence * 100).toFixed(1)}%
                        </Text>
                      </View>
                    </View>
                  ))}
                </View>
              )}
            </View>
          )}

          {regionInfo && (
            <View style={styles.regionCard}>
              <View style={styles.regionHeader}>
                <Icon name="location-on" size={20} color="#4CAF50" />
                <Text style={styles.sectionTitle}>区域信息</Text>
              </View>
              
              <View style={styles.regionContent}>
                <Text style={styles.regionName}>{regionInfo.region}</Text>
                <Text style={styles.regionMeta}>
                  气候带: {regionInfo.climate_zone || '未知'}
                </Text>
                <Text style={styles.regionMeta}>
                  土壤类型: {regionInfo.soil_type || '未知'}
                </Text>
                
                {regionInfo.common_diseases?.length > 0 && (
                  <View style={styles.commonDiseases}>
                    <Text style={styles.commonDiseasesLabel}>区域常见病害:</Text>
                    <View style={styles.diseaseTags}>
                      {regionInfo.common_diseases.map((disease, idx) => (
                        <View key={idx} style={styles.diseaseTag}>
                          <Text style={styles.diseaseTagText}>{disease}</Text>
                        </View>
                      ))}
                    </View>
                  </View>
                )}
              </View>
            </View>
          )}

          {pesticideRec && (
            <View style={styles.pesticideCard}>
              <View style={styles.pesticideHeader}>
                <Icon name="local-pharmacy" size={20} color="#4CAF50" />
                <Text style={styles.sectionTitle}>用药方案推荐</Text>
              </View>

              {pesticideRec.primary_recommendation && (
                <View style={styles.primaryRecommendation}>
                  <View style={styles.recommendationLabel}>
                    <Icon name="star" size={16} color="#FFD700" />
                    <Text style={styles.recommendationLabelText}>首选方案</Text>
                  </View>
                  
                  <Text style={styles.pesticideName}>
                    {pesticideRec.primary_recommendation.name}
                  </Text>
                  
                  <View style={styles.pesticideMeta}>
                    <View style={styles.pesticideMetaItem}>
                      <Icon name="category" size={14} color="#757575" />
                      <Text style={styles.pesticideMetaText}>
                        {pesticideRec.primary_recommendation.category}
                      </Text>
                    </View>
                    <View style={styles.pesticideMetaItem}>
                      <Icon name="science" size={14} color="#757575" />
                      <Text style={styles.pesticideMetaText}>
                        {pesticideRec.primary_recommendation.active_ingredient}
                      </Text>
                    </View>
                  </View>

                  <View style={styles.pesticideDetailRow}>
                    <Text style={styles.pesticideDetailLabel}>使用方法:</Text>
                    <Text style={styles.pesticideDetailText}>
                      {pesticideRec.primary_recommendation.usage_method}
                    </Text>
                  </View>

                  <View style={styles.pesticideDetailRow}>
                    <Text style={styles.pesticideDetailLabel}>推荐用量:</Text>
                    <Text style={styles.pesticideDetailText}>
                      {pesticideRec.primary_recommendation.dosage}
                    </Text>
                  </View>

                  <View style={styles.pesticideDetailRow}>
                    <Text style={styles.pesticideDetailLabel}>安全间隔期:</Text>
                    <Text style={styles.pesticideDetailText}>
                      {pesticideRec.primary_recommendation.safety_interval}
                    </Text>
                  </View>

                  <TouchableOpacity
                    style={styles.viewDetailButton}
                    onPress={() => handleViewPesticideDetail(pesticideRec.primary_recommendation)}
                  >
                    <Text style={styles.viewDetailText}>查看完整用药方案</Text>
                    <Icon name="chevron-right" size={18} color="#4CAF50" />
                  </TouchableOpacity>
                </View>
              )}

              {pesticideRec.alternative_recommendations?.length > 0 && (
                <View style={styles.alternativeSection}>
                  <Text style={styles.alternativeTitle}>替代方案</Text>
                  {pesticideRec.alternative_recommendations.map((alt, idx) => (
                    <TouchableOpacity
                      key={idx}
                      style={styles.alternativeItem}
                      onPress={() => handleViewPesticideDetail(alt)}
                    >
                      <View style={styles.alternativeLeft}>
                        <Icon name="medicine" size={18} color="#757575" />
                        <View>
                          <Text style={styles.alternativeName}>{alt.name}</Text>
                          <Text style={styles.alternativeCategory}>{alt.category}</Text>
                        </View>
                      </View>
                      <Icon name="chevron-right" size={18} color="#BDBDBD" />
                    </TouchableOpacity>
                  ))}
                </View>
              )}

              {pesticideRec.application_guidance && (
                <View style={styles.guidanceSection}>
                  <Text style={styles.guidanceTitle}>使用指导</Text>
                  
                  {pesticideRec.application_guidance.severity_based?.length > 0 && (
                    <View style={styles.guidanceItem}>
                      <Icon name="trending-up" size={18} color="#FF9800" />
                      <View style={styles.guidanceContent}>
                        <Text style={styles.guidanceLabel}>根据病情:</Text>
                        {pesticideRec.application_guidance.severity_based.map((item, idx) => (
                          <Text key={idx} style={styles.guidanceText}>• {item}</Text>
                        ))}
                      </View>
                    </View>
                  )}

                  {pesticideRec.application_guidance.prevention_tips?.length > 0 && (
                    <View style={styles.guidanceItem}>
                      <Icon name="health-and-safety" size={18} color="#4CAF50" />
                      <View style={styles.guidanceContent}>
                        <Text style={styles.guidanceLabel}>预防建议:</Text>
                        {pesticideRec.application_guidance.prevention_tips.map((item, idx) => (
                          <Text key={idx} style={styles.guidanceText}>• {item}</Text>
                        ))}
                      </View>
                    </View>
                  )}
                </View>
              )}
            </View>
          )}

          <View style={styles.notesCard}>
            <View style={styles.notesHeader}>
              <Icon name="note-add" size={20} color="#4CAF50" />
              <Text style={styles.sectionTitle}>备注</Text>
            </View>
            
            <TextInput
              style={styles.notesInput}
              placeholder="请输入备注内容..."
              placeholderTextColor="#9E9E9E"
              value={notes}
              onChangeText={setNotes}
              multiline={true}
              numberOfLines={4}
              textAlignVertical="top"
              editable={!saving}
            />
            
            <TouchableOpacity
              style={[
                styles.saveButton,
                saving && styles.saveButtonDisabled
              ]}
              onPress={handleSaveNotes}
              disabled={saving}
            >
              {saving ? (
                <>
                  <ActivityIndicator size="small" color="#fff" />
                  <Text style={styles.saveButtonText}>保存中...</Text>
                </>
              ) : (
                <>
                  <Icon name="save" size={20} color="#fff" />
                  <Text style={styles.saveButtonText}>保存备注</Text>
                </>
              )}
            </TouchableOpacity>
          </View>

          <View style={styles.disclaimerCard}>
            <Icon name="info-outline" size={18} color="#757575" />
            <Text style={styles.disclaimerText}>
              AI 识别结果仅供参考，具体诊断和用药请咨询专业农业技术人员。
            </Text>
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
  scrollView: {
    flex: 1,
  },
  imageSection: {
    height: 280,
    backgroundColor: '#000',
  },
  diagnosisImage: {
    width: '100%',
    height: '100%',
  },
  imagePlaceholder: {
    width: '100%',
    height: '100%',
    justifyContent: 'center',
    alignItems: 'center',
  },
  resultSection: {
    padding: 16,
    gap: 16,
  },
  statusHeader: {
    alignItems: 'center',
    marginBottom: 8,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    gap: 8,
  },
  healthyBadge: {
    backgroundColor: '#4CAF50',
  },
  confidentBadge: {
    backgroundColor: '#2196F3',
  },
  warningBadge: {
    backgroundColor: '#FF9800',
  },
  statusBadgeText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#fff',
  },
  diseaseCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#212121',
  },
  diseaseNameRow: {
    marginTop: 12,
    marginBottom: 16,
  },
  diseaseName: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#212121',
  },
  confidenceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  confidenceIndicator: {
    flex: 1,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#E0E0E0',
    overflow: 'hidden',
  },
  confidenceFill: {
    height: '100%',
    borderRadius: 4,
  },
  confidenceInfo: {
    alignItems: 'flex-end',
    minWidth: 80,
  },
  confidenceValue: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  confidenceLabel: {
    fontSize: 12,
  },
  metaInfo: {
    marginTop: 16,
    gap: 8,
  },
  metaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  metaText: {
    fontSize: 13,
    color: '#757575',
  },
  offlineText: {
    color: '#FF9800',
  },
  predictionsCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  predictionsHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  predictionsList: {
    marginTop: 12,
    gap: 12,
  },
  predictionItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  predictionLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  predictionRank: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: '#F5F5F5',
    textAlign: 'center',
    lineHeight: 24,
    fontSize: 12,
    fontWeight: '600',
    color: '#757575',
  },
  predictionName: {
    fontSize: 14,
    fontWeight: '500',
    color: '#212121',
  },
  predictionLabel: {
    fontSize: 12,
    color: '#757575',
    marginTop: 2,
  },
  predictionRight: {
    alignItems: 'flex-end',
  },
  predictionConfidence: {
    fontSize: 14,
    fontWeight: '600',
  },
  regionCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  regionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  regionContent: {
    marginTop: 12,
    gap: 8,
  },
  regionName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#212121',
  },
  regionMeta: {
    fontSize: 13,
    color: '#757575',
  },
  commonDiseases: {
    marginTop: 8,
  },
  commonDiseasesLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: '#212121',
    marginBottom: 8,
  },
  diseaseTags: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  diseaseTag: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: '#E8F5E9',
  },
  diseaseTagText: {
    fontSize: 12,
    color: '#4CAF50',
  },
  pesticideCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  pesticideHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  primaryRecommendation: {
    marginTop: 16,
    padding: 16,
    backgroundColor: '#E8F5E9',
    borderRadius: 12,
    gap: 12,
  },
  recommendationLabel: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  recommendationLabelText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#388E3C',
  },
  pesticideName: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#212121',
  },
  pesticideMeta: {
    flexDirection: 'row',
    gap: 16,
  },
  pesticideMetaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  pesticideMetaText: {
    fontSize: 13,
    color: '#757575',
  },
  pesticideDetailRow: {
    gap: 4,
  },
  pesticideDetailLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: '#212121',
  },
  pesticideDetailText: {
    fontSize: 13,
    color: '#757575',
    lineHeight: 18,
  },
  viewDetailButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 8,
    paddingVertical: 10,
    borderTopWidth: 1,
    borderTopColor: 'rgba(76, 175, 80, 0.3)',
  },
  viewDetailText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#4CAF50',
  },
  alternativeSection: {
    marginTop: 16,
  },
  alternativeTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#212121',
    marginBottom: 8,
  },
  alternativeItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 12,
    backgroundColor: '#FAFAFA',
    borderRadius: 8,
    marginBottom: 8,
  },
  alternativeLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  alternativeName: {
    fontSize: 14,
    fontWeight: '500',
    color: '#212121',
  },
  alternativeCategory: {
    fontSize: 12,
    color: '#757575',
    marginTop: 2,
  },
  guidanceSection: {
    marginTop: 16,
    padding: 16,
    backgroundColor: '#FFF8E1',
    borderRadius: 12,
    gap: 12,
  },
  guidanceTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#F57C00',
  },
  guidanceItem: {
    flexDirection: 'row',
    gap: 12,
  },
  guidanceContent: {
    flex: 1,
    gap: 4,
  },
  guidanceLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: '#212121',
  },
  guidanceText: {
    fontSize: 13,
    color: '#757575',
    lineHeight: 18,
  },
  notesCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
    gap: 12,
  },
  notesHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 4,
  },
  notesInput: {
    height: 100,
    borderWidth: 1,
    borderColor: '#E0E0E0',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: '#212121',
    backgroundColor: '#FAFAFA',
    textAlignVertical: 'top',
  },
  saveButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    borderRadius: 12,
    backgroundColor: '#4CAF50',
    gap: 8,
  },
  saveButtonDisabled: {
    backgroundColor: '#A5D6A7',
  },
  saveButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  disclaimerCard: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    padding: 16,
    backgroundColor: '#fff',
    borderRadius: 16,
    marginBottom: 24,
  },
  disclaimerText: {
    flex: 1,
    fontSize: 12,
    color: '#757575',
    lineHeight: 18,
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
});

export default DiagnosisScreen;
