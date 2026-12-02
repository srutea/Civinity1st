import { Stack } from 'expo-router';

import { COLORS, FONTS } from '../../src/constants/theme';

export default function AuthLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: COLORS.white },
        headerTintColor: COLORS.pinterestRed,
        headerTitleStyle: { fontFamily: FONTS.headingOswald, fontSize: 18, color: COLORS.ink },
        headerShadowVisible: false,
        contentStyle: { backgroundColor: COLORS.white },
        animation: 'slide_from_right',
      }}
    >
      <Stack.Screen name="welcome" options={{ headerShown: false }} />
      <Stack.Screen name="register" options={{ title: 'Citizen Registration' }} />
      <Stack.Screen name="verify-identity" options={{ title: 'Identity Verification' }} />
      <Stack.Screen name="login" options={{ title: 'Secure Citizen Login' }} />
      <Stack.Screen name="login-otp" options={{ title: 'Verify Your Identity' }} />
      <Stack.Screen
        name="registration-status"
        options={{ title: 'Verification Status', headerBackVisible: false }}
      />
    </Stack>
  );
}
