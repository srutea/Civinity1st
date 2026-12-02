import { SafeAreaView } from 'react-native-safe-area-context';

import { HomeNewsFeedView } from '../src/components/news/HomeNewsFeedView';
import { COLORS } from '../src/constants/theme';

export default function PublicNewsFeedScreen() {
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: COLORS.white }} edges={['bottom']}>
      <HomeNewsFeedView />
    </SafeAreaView>
  );
}
