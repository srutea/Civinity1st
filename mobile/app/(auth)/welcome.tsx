import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { CitizenLogo } from '../../src/components/common/CitizenLogo';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';

export default function WelcomeScreen() {
  const router = useRouter();

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.portalBanner}>
          <Ionicons name="shield-outline" size={16} color={COLORS.chocopie} />
          <Text style={styles.portalBannerText}>
            BANGLADESH CIVIC VERIFICATION PORTAL
          </Text>
        </View>

        <View style={styles.heroCard}>
          <CitizenLogo size="lg" />

          <Text style={styles.appName}>Civinity</Text>
          <Text style={styles.tagline}>Know What&apos;s Happening Around You</Text>

          <Text style={styles.description}>
            Register securely with your National ID or Birth Certificate to receive
            verified local news, report nearby public issues, and protect your community
            from misinformation.
          </Text>

          <View style={styles.trustGrid}>
            <View style={styles.trustItem}>
              <Ionicons name="location-outline" size={18} color={COLORS.chocopie} />
              <Text style={styles.trustText}>Live Area Alerts</Text>
            </View>
            <View style={styles.trustItem}>
              <Ionicons name="checkmark-done-outline" size={18} color={COLORS.chocopie} />
              <Text style={styles.trustText}>AI + Citizen Proof</Text>
            </View>
            <View style={styles.trustItem}>
              <Ionicons name="lock-closed-outline" size={18} color={COLORS.chocopie} />
              <Text style={styles.trustText}>Passwordless OTP</Text>
            </View>
          </View>
        </View>

        <View style={styles.noticeCard}>
          <Ionicons name="information-circle-outline" size={20} color={COLORS.chocopie} />
          <Text style={styles.noticeText}>
            No password required. Verified citizens sign in securely using their NID or
            Birth Certificate number and mobile OTP.
          </Text>
        </View>

        <View style={styles.actions}>
          <PrimaryButton
            label="Create Account"
            variant="primary"
            onPress={() => router.push('/register')}
          />
          <PrimaryButton
            label="Login"
            variant="secondary"
            onPress={() => router.push('/login')}
          />
          <PrimaryButton
            label="Browse Local News"
            variant="outline"
            onPress={() => router.push('/news-feed')}
          />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: COLORS.skyBlue,
  },
  container: {
    flexGrow: 1,
    padding: SPACING.md,
    justifyContent: 'space-between',
    gap: SPACING.md,
  },
  portalBanner: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestTint,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.pinterestRed,
  },
  portalBannerText: {
    fontFamily: FONTS.subheadingOswald,
    fontSize: 12,
    letterSpacing: 0.8,
    color: COLORS.pinterestRedDark,
  },
  heroCard: {
    backgroundColor: COLORS.white,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.pinterestRed,
    padding: SPACING.lg,
    alignItems: 'center',
    gap: SPACING.sm,
  },
  appName: {
    fontFamily: FONTS.displayCute,
    fontSize: 38,
    lineHeight: 44,
    letterSpacing: -0.5,
    color: COLORS.pinterestRed,
    marginTop: SPACING.xs,
  },
  tagline: {
    fontFamily: FONTS.headingOswald,
    fontSize: 19,
    color: COLORS.chocopie,
    textAlign: 'center',
  },
  description: {
    fontFamily: FONTS.body,
    fontSize: 14.5,
    lineHeight: 22,
    color: COLORS.textSecondary,
    textAlign: 'center',
  },
  trustGrid: {
    width: '100%',
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 6,
    marginTop: SPACING.sm,
  },
  trustItem: {
    flex: 1,
    backgroundColor: COLORS.surface,
    borderRadius: RADII.sm,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    paddingVertical: 8,
    paddingHorizontal: 6,
    alignItems: 'center',
    gap: 4,
  },
  trustText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 11.5,
    color: COLORS.chocopie,
    textAlign: 'center',
  },
  noticeCard: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: SPACING.sm,
    backgroundColor: COLORS.lavenderSoft,
    borderRadius: RADII.md,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
  },
  noticeText: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 13.5,
    lineHeight: 20,
    color: COLORS.chocopie,
  },
  actions: {
    gap: SPACING.sm,
    paddingBottom: SPACING.sm,
  },
});
