import { Redirect } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';

import { HomeNewsFeedView } from '../src/components/news/HomeNewsFeedView';
import { COLORS } from '../src/constants/theme';
import { useAuthStore } from '../src/store/authStore';

export default function AuthenticatedHomeScreen() {
  const { isAuthenticated, user } = useAuthStore();

  if (!isAuthenticated || !user) {
    return <Redirect href="/welcome" />;
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: COLORS.white }} edges={['bottom']}>
      <HomeNewsFeedView />
    </SafeAreaView>
  );
}
