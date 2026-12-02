import { Ionicons } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { newsService } from '../../services/news/newsService';
import { BangladeshArea } from '../../types/news';
import { LoadingIndicator } from '../common/LoadingIndicator';

interface LocationExplorerModalProps {
  visible: boolean;
  onClose: () => void;
  selectedAreaId: number | null;
  selectedRadiusKm: number | null;
  onSelectArea: (area: BangladeshArea) => void;
  onSelectAllBangladesh: () => void;
  onUseLiveGPS: () => Promise<void>;
  onSelectRadius: (radiusKm: number | null) => void;
}

const RADIUS_OPTIONS: { label: string; value: number | null }[] = [
  { label: '5 km', value: 5 },
  { label: '15 km', value: 15 },
  { label: '30 km', value: 30 },
  { label: 'All Distance', value: null },
];

export function LocationExplorerModal({
  visible,
  onClose,
  selectedAreaId,
  selectedRadiusKm,
  onSelectArea,
  onSelectAllBangladesh,
  onUseLiveGPS,
  onSelectRadius,
}: LocationExplorerModalProps) {
  const [search, setSearch] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['bd-areas', search],
    queryFn: () => newsService.fetchAreas(search),
    enabled: visible,
  });

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.header}>
            <Text style={styles.title}>Explore Bangladesh Locations</Text>
            <Pressable onPress={onClose} hitSlop={10}>
              <Ionicons name="close" size={22} color={COLORS.ink} />
            </Pressable>
          </View>

          <View style={styles.topActions}>
            <Pressable
              onPress={async () => {
                await onUseLiveGPS();
                onClose();
              }}
              style={styles.gpsBtn}
            >
              <Ionicons name="navigate" size={16} color={COLORS.white} />
              <Text style={styles.gpsBtnText}>Use Live GPS</Text>
            </Pressable>

            <Pressable
              onPress={() => {
                onSelectAllBangladesh();
                onClose();
              }}
              style={styles.allBdBtn}
            >
              <Ionicons name="globe-outline" size={16} color={COLORS.pinterestRed} />
              <Text style={styles.allBdBtnText}>All Bangladesh</Text>
            </Pressable>
          </View>

          <View style={styles.radiusSection}>
            <Text style={styles.sectionLabel}>Discovery Radius</Text>
            <View style={styles.radiusRow}>
              {RADIUS_OPTIONS.map((opt) => {
                const active = selectedRadiusKm === opt.value;
                return (
                  <Pressable
                    key={opt.label}
                    onPress={() => onSelectRadius(opt.value)}
                    style={[styles.radiusChip, active && styles.radiusChipActive]}
                  >
                    <Text
                      style={[
                        styles.radiusChipText,
                        active && styles.radiusChipTextActive,
                      ]}
                    >
                      {opt.label}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>

          <View style={styles.searchBox}>
            <Ionicons name="search" size={18} color={COLORS.inkMuted} />
            <TextInput
              value={search}
              onChangeText={setSearch}
              placeholder="Search district, upazila, or division..."
              placeholderTextColor={COLORS.inkMuted}
              style={styles.searchInput}
            />
          </View>

          <ScrollView contentContainerStyle={styles.list}>
            {isLoading ? (
              <LoadingIndicator message="Loading Bangladesh areas..." />
            ) : (
              (data?.areas ?? []).map((area) => {
                const active = selectedAreaId === area.id;
                return (
                  <Pressable
                    key={area.id}
                    onPress={() => {
                      onSelectArea(area);
                      onClose();
                    }}
                    style={[styles.areaRow, active && styles.areaRowActive]}
                  >
                    <View style={styles.areaInfo}>
                      <Text style={styles.areaName}>{area.display_label}</Text>
                      <Text style={styles.areaMeta}>
                        {area.level} • {area.name_bn}
                      </Text>
                    </View>
                    {active ? (
                      <Ionicons
                        name="checkmark-circle"
                        size={20}
                        color={COLORS.pinterestRed}
                      />
                    ) : (
                      <Ionicons name="chevron-forward" size={18} color={COLORS.inkMuted} />
                    )}
                  </Pressable>
                );
              })
            )}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(17, 17, 17, 0.48)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: COLORS.white,
    borderTopLeftRadius: RADII.lg,
    borderTopRightRadius: RADII.lg,
    borderTopWidth: 2,
    borderColor: COLORS.ink,
    maxHeight: '85%',
    paddingBottom: SPACING.md,
  },
  header: {
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.md,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.lineSoft,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 18,
    color: COLORS.ink,
  },
  topActions: {
    flexDirection: 'row',
    gap: SPACING.sm,
    paddingHorizontal: SPACING.md,
    paddingTop: SPACING.sm,
  },
  gpsBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestRed,
    paddingVertical: 10,
    borderRadius: RADII.pill,
  },
  gpsBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.white,
  },
  allBdBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestTint,
    borderWidth: 1.5,
    borderColor: COLORS.pinterestRed,
    paddingVertical: 10,
    borderRadius: RADII.pill,
  },
  allBdBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.pinterestRed,
  },
  radiusSection: {
    paddingHorizontal: SPACING.md,
    paddingTop: SPACING.sm,
    gap: 6,
  },
  sectionLabel: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.inkMuted,
  },
  radiusRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  radiusChip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.lineSoft,
    backgroundColor: COLORS.white,
  },
  radiusChipActive: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestTint,
  },
  radiusChipText: {
    fontFamily: FONTS.bodyMedium,
    fontSize: 12.5,
    color: COLORS.ink,
  },
  radiusChipTextActive: {
    fontFamily: FONTS.bodySemiBold,
    color: COLORS.pinterestRedDark,
  },
  searchBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginHorizontal: SPACING.md,
    marginTop: SPACING.sm,
    paddingHorizontal: 12,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.pinterestBlush,
    minHeight: 44,
  },
  searchInput: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.ink,
  },
  list: {
    padding: SPACING.md,
    gap: 8,
  },
  areaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: SPACING.sm + 2,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.lineSoft,
    backgroundColor: COLORS.white,
  },
  areaRowActive: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestBlush,
  },
  areaInfo: {
    flex: 1,
    gap: 2,
  },
  areaName: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14.5,
    color: COLORS.ink,
  },
  areaMeta: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
});
