import { Ionicons } from '@expo/vector-icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import {
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { newsService } from '../../services/news/newsService';
import { useAuthStore } from '../../store/authStore';
import { useLocationStore } from '../../store/locationStore';
import { NewsItemSummary } from '../../types/news';
import { CitizenLogo } from '../common/CitizenLogo';
import { ErrorMessage } from '../common/ErrorMessage';
import { LoadingIndicator } from '../common/LoadingIndicator';
import { LocationVerifyModal } from '../verification/LocationVerifyModal';
import { LocationExplorerModal } from './LocationExplorerModal';
import { NewsFeedCard } from './NewsFeedCard';

const CATEGORY_TABS: { key: string; label: string }[] = [
  { key: 'ALL', label: 'All' },
  { key: 'BREAKING', label: 'Breaking' },
  { key: 'WEATHER_FLOOD', label: 'Weather/Flood' },
  { key: 'TRAFFIC', label: 'Traffic' },
  { key: 'UTILITIES', label: 'Utilities' },
  { key: 'RUMOR_ALERT', label: 'Rumor Alert' },
  { key: 'HEALTH', label: 'Health' },
  { key: 'CIVIC_ISSUE', label: 'Civic' },
];

export function HomeNewsFeedView() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { isAuthenticated, user, signOut } = useAuthStore();
  const {
    mode,
    areaId,
    areaLabel,
    coords,
    radiusKm,
    isLocating,
    locationNotice,
    refreshLiveGPS,
    selectManualArea,
    selectAllBangladesh,
    setRadiusKm,
    clearNotice,
  } = useLocationStore();

  const [category, setCategory] = useState('ALL');
  const [search, setSearch] = useState('');
  const [explorerOpen, setExplorerOpen] = useState(false);
  const [verifyTarget, setVerifyTarget] = useState<NewsItemSummary | null>(null);

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: [
      'news-feed',
      mode,
      areaId,
      coords?.latitude,
      coords?.longitude,
      radiusKm,
      category,
      search,
    ],
    queryFn: () =>
      newsService.fetchNewsFeed({
        lat: coords?.latitude ?? null,
        lng: coords?.longitude ?? null,
        areaId: mode === 'MANUAL' ? areaId : null,
        radiusKm,
        category,
        q: search,
      }),
    retry: 1,
  });

  return (
    <View style={styles.root}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={isFetching}
            onRefresh={() => {
              void refetch();
            }}
          />
        }
      >
        <View style={styles.topBar}>
          <View style={styles.brandGroup}>
            <CitizenLogo size="sm" />
            <View>
              <Text style={styles.brandTitle}>Civinity</Text>
              <Text style={styles.brandSubtitle}>
                {isAuthenticated && user
                  ? `${user.full_name} • ${user.verification_status}`
                  : 'Public Local News Explorer'}
              </Text>
            </View>
          </View>

          {isAuthenticated ? (
            <Pressable
              onPress={async () => {
                await signOut();
                router.replace('/welcome');
              }}
              style={styles.authPill}
            >
              <Text style={styles.authPillText}>Sign Out</Text>
            </Pressable>
          ) : (
            <Pressable
              onPress={() => router.push('/login')}
              style={styles.authPillPrimary}
            >
              <Text style={styles.authPillPrimaryText}>Login</Text>
            </Pressable>
          )}
        </View>

        <View style={styles.locationCard}>
          <View style={styles.locationTop}>
            <View style={styles.locationTitleWrap}>
              <Ionicons name="location" size={18} color={COLORS.pinterestRed} />
              <View style={{ flex: 1 }}>
                <Text style={styles.locationTitle}>{areaLabel}</Text>
                <Text style={styles.locationSub}>
                  {mode === 'GPS'
                    ? 'Foreground GPS active (never publicly shared)'
                    : radiusKm
                    ? `Exploring within ${radiusKm} km`
                    : 'Viewing verified & community news across Bangladesh'}
                </Text>
              </View>
            </View>
          </View>

          <View style={styles.locationButtons}>
            <Pressable
              onPress={() => refreshLiveGPS()}
              disabled={isLocating}
              style={styles.gpsBtn}
            >
              <Ionicons name="navigate" size={15} color={COLORS.white} />
              <Text style={styles.gpsBtnText}>
                {isLocating ? 'Locating...' : 'Use Live GPS'}
              </Text>
            </Pressable>

            <Pressable
              onPress={() => setExplorerOpen(true)}
              style={styles.exploreBtn}
            >
              <Ionicons name="map-outline" size={15} color={COLORS.ink} />
              <Text style={styles.exploreBtnText}>Change Area</Text>
            </Pressable>
          </View>

          {locationNotice ? (
            <Pressable onPress={clearNotice} style={styles.noticeStrip}>
              <Text style={styles.noticeText}>{locationNotice}</Text>
            </Pressable>
          ) : null}
        </View>

        <View style={styles.searchBar}>
          <Ionicons name="search" size={18} color={COLORS.inkMuted} />
          <TextInput
            value={search}
            onChangeText={setSearch}
            placeholder="Search local news, areas, or rumors..."
            placeholderTextColor={COLORS.inkMuted}
            style={styles.searchInput}
          />
        </View>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.categoryRow}
        >
          {CATEGORY_TABS.map((tab) => {
            const active = category === tab.key;
            return (
              <Pressable
                key={tab.key}
                onPress={() => setCategory(tab.key)}
                style={[styles.catPill, active && styles.catPillActive]}
              >
                <Text style={[styles.catPillText, active && styles.catPillTextActive]}>
                  {tab.label}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>

        {isLoading ? (
          <LoadingIndicator message="Loading location-based news feed..." />
        ) : isError ? (
          <View style={styles.errorWrap}>
            <ErrorMessage
              message={
                error instanceof Error
                  ? error.message
                  : 'Unable to load news feed right now.'
              }
            />
            <Pressable onPress={() => refetch()} style={styles.retryBtn}>
              <Text style={styles.retryBtnText}>Retry</Text>
            </Pressable>
          </View>
        ) : (data?.results ?? []).length === 0 ? (
          <View style={styles.emptyCard}>
            <Ionicons name="newspaper-outline" size={28} color={COLORS.pinterestRed} />
            <Text style={styles.emptyTitle}>No News Found Nearby</Text>
            <Text style={styles.emptyText}>
              Try widening your discovery radius or exploring another Bangladesh district.
            </Text>
            <Pressable onPress={() => setExplorerOpen(true)} style={styles.retryBtn}>
              <Text style={styles.retryBtnText}>Explore Other Locations</Text>
            </Pressable>
          </View>
        ) : (
          <View style={styles.feedList}>
            {(data?.results ?? []).map((item) => (
              <NewsFeedCard
                key={item.id}
                item={item}
                onOpenDetail={() =>
                  router.push({
                    pathname: '/news/[id]',
                    params: { id: item.id },
                  })
                }
                onVerifyPress={() => setVerifyTarget(item)}
              />
            ))}
          </View>
        )}
      </ScrollView>

      <LocationExplorerModal
        visible={explorerOpen}
        onClose={() => setExplorerOpen(false)}
        selectedAreaId={areaId}
        selectedRadiusKm={radiusKm}
        onSelectArea={selectManualArea}
        onSelectAllBangladesh={selectAllBangladesh}
        onUseLiveGPS={async () => {
          await refreshLiveGPS();
        }}
        onSelectRadius={setRadiusKm}
      />

      <LocationVerifyModal
        visible={Boolean(verifyTarget)}
        news={verifyTarget}
        onClose={() => setVerifyTarget(null)}
        onVerifiedSuccess={() => {
          queryClient.invalidateQueries({ queryKey: ['news-feed'] });
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: COLORS.white,
  },
  container: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: SPACING.xl,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: SPACING.sm,
  },
  brandGroup: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    flex: 1,
  },
  brandTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 22,
    color: COLORS.pinterestRed,
  },
  brandSubtitle: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  authPill: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.white,
  },
  authPillText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.ink,
  },
  authPillPrimary: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: RADII.pill,
    backgroundColor: COLORS.pinterestRed,
  },
  authPillPrimaryText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.white,
  },
  locationCard: {
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.pinterestRed,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  locationTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  locationTitleWrap: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    flex: 1,
  },
  locationTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 15.5,
    color: COLORS.ink,
  },
  locationSub: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  locationButtons: {
    flexDirection: 'row',
    gap: SPACING.sm,
  },
  gpsBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestRed,
    paddingVertical: 9,
    borderRadius: RADII.pill,
  },
  gpsBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.white,
  },
  exploreBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: COLORS.white,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    paddingVertical: 9,
    borderRadius: RADII.pill,
  },
  exploreBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.ink,
  },
  noticeStrip: {
    backgroundColor: COLORS.white,
    borderRadius: RADII.sm,
    padding: 8,
    borderWidth: 1,
    borderColor: COLORS.pinterestRed,
  },
  noticeText: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.pinterestRedDark,
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 14,
    minHeight: 46,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.white,
  },
  searchInput: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.ink,
  },
  categoryRow: {
    gap: 8,
    paddingVertical: 2,
  },
  catPill: {
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.lineSoft,
    backgroundColor: COLORS.white,
  },
  catPillActive: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestRed,
  },
  catPillText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.ink,
  },
  catPillTextActive: {
    color: COLORS.white,
  },
  feedList: {
    gap: SPACING.md,
  },
  errorWrap: {
    gap: SPACING.sm,
  },
  retryBtn: {
    alignSelf: 'flex-start',
    backgroundColor: COLORS.pinterestRed,
    paddingHorizontal: 16,
    paddingVertical: 9,
    borderRadius: RADII.pill,
  },
  retryBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.white,
  },
  emptyCard: {
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.lg,
    borderWidth: 1.5,
    borderColor: COLORS.pinterestRed,
    padding: SPACING.lg,
    alignItems: 'center',
    gap: SPACING.xs,
  },
  emptyTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 17,
    color: COLORS.ink,
  },
  emptyText: {
    fontFamily: FONTS.body,
    fontSize: 13,
    textAlign: 'center',
    color: COLORS.inkMuted,
  },
});
