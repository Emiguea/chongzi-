import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { StatusBar } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import HomeScreen from './src/screens/HomeScreen';
import CameraScreen from './src/screens/CameraScreen';
import DiagnosisScreen from './src/screens/DiagnosisScreen';
import HistoryScreen from './src/screens/HistoryScreen';
import SettingsScreen from './src/screens/SettingsScreen';
import SyncScreen from './src/screens/SyncScreen';
import PesticideDetailScreen from './src/screens/PesticideDetailScreen';

const Stack = createNativeStackNavigator();

const App: React.FC = () => {
  return (
    <SafeAreaProvider>
      <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />
      <NavigationContainer>
        <Stack.Navigator
          initialRouteName="Home"
          screenOptions={{
            headerStyle: {
              backgroundColor: '#4CAF50',
            },
            headerTintColor: '#fff',
            headerTitleStyle: {
              fontWeight: 'bold',
            },
            headerBackTitle: '返回',
          }}
        >
          <Stack.Screen
            name="Home"
            component={HomeScreen}
            options={{ title: '病虫害识别' }}
          />
          <Stack.Screen
            name="Camera"
            component={CameraScreen}
            options={{ title: '拍照识别', headerShown: false }}
          />
          <Stack.Screen
            name="Diagnosis"
            component={DiagnosisScreen}
            options={{ title: '诊断结果' }}
          />
          <Stack.Screen
            name="History"
            component={HistoryScreen}
            options={{ title: '诊断历史' }}
          />
          <Stack.Screen
            name="Settings"
            component={SettingsScreen}
            options={{ title: '设置' }}
          />
          <Stack.Screen
            name="Sync"
            component={SyncScreen}
            options={{ title: '云端同步' }}
          />
          <Stack.Screen
            name="PesticideDetail"
            component={PesticideDetailScreen}
            options={{ title: '用药方案详情' }}
          />
        </Stack.Navigator>
      </NavigationContainer>
    </SafeAreaProvider>
  );
};

export default App;
