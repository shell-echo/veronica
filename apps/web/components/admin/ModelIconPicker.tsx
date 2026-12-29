'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Check, ChevronDown, Link2, RotateCcw } from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { ModelIcon, ModelPresetSvg } from '@/components/workspace/ModelIcon';
import {
  BUILTIN_MODEL_ICON_PRESETS,
  getPresetIconLabel,
  isBuiltinModelIconKey,
  validateModelIconValue,
  type BuiltinModelIconKey,
} from '@/lib/workspace/modelIcons';

export interface ModelIconPickerProps {
  value: string;
  onChange: (nextValue: string) => void;
  /** Used for smart fallback preview when `value` is empty. */
  previewModelId?: string;
  /** Used for inherited preview when `value` is empty (e.g. offering inherits provider icon). */
  fallbackProviderIcon?: string | null;
  previewModelRole?: string | null;
  inheritLabel?: string;
  compact?: boolean;
  disabled?: boolean;
  className?: string;
}

export function ModelIconPicker({
  value,
  onChange,
  previewModelId = '',
  fallbackProviderIcon,
  previewModelRole,
  inheritLabel,
  compact = false,
  disabled = false,
  className,
}: ModelIconPickerProps) {
  const { locale, t } = useI18n();
  const [open, setOpen] = useState(false);
  const [urlDraft, setUrlDraft] = useState('');

  const trimmedValue = value.trim();
  const isCustomUrl = Boolean(trimmedValue && !isBuiltinModelIconKey(trimmedValue));

  useEffect(() => {
    if (open) {
      setUrlDraft(isCustomUrl ? trimmedValue : '');
    }
  }, [open, isCustomUrl, trimmedValue]);

  const brandPresets = useMemo(
    () => BUILTIN_MODEL_ICON_PRESETS.filter((p) => p.group === 'brand'),
    [],
  );
  const capabilityPresets = useMemo(
    () => BUILTIN_MODEL_ICON_PRESETS.filter((p) => p.group === 'capability'),
    [],
  );

  const urlValidation = useMemo(() => {
    const clean = urlDraft.trim();
    if (!clean) return null;
    const res = validateModelIconValue(clean);
    if (!res.valid || res.kind !== 'url') {
      return { valid: false as const, reason: res.reason };
    }
    return { valid: true as const, normalized: res.normalized! };
  }, [urlDraft]);

  const currentLabel = useMemo(() => {
    if (!trimmedValue) {
      return inheritLabel || t('admin.iconPicker.autoLabel');
    }
    if (isBuiltinModelIconKey(trimmedValue)) {
      return getPresetIconLabel(trimmedValue.toLowerCase() as BuiltinModelIconKey, locale);
    }
    return t('admin.iconPicker.customUrlBadge');
  }, [trimmedValue, inheritLabel, locale, t]);

  const handleSelectPreset = (key: BuiltinModelIconKey) => {
    onChange(key);
    setOpen(false);
  };

  const handleClear = () => {
    onChange('');
    setUrlDraft('');
    setOpen(false);
  };

  const handleApplyUrl = () => {
    if (!urlValidation?.valid) return;
    onChange(urlValidation.normalized);
    setOpen(false);
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          disabled={disabled}
          className={cn(
            'justify-between gap-2 font-normal',
            compact ? 'h-7 px-2 text-[11px]' : 'h-8 px-2.5 text-xs',
            className,
          )}
          aria-label={t('admin.iconPicker.ariaLabel')}
          title={trimmedValue || currentLabel}
        >
          <span className="flex min-w-0 items-center gap-1.5">
            <ModelIcon
              modelId={previewModelId}
              offeringIcon={trimmedValue || null}
              providerIcon={fallbackProviderIcon}
              modelRole={previewModelRole}
              className="size-3.5 shrink-0"
            />
            <span className="truncate">{currentLabel}</span>
          </span>
          <ChevronDown className="size-3 shrink-0 opacity-60" />
        </Button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        collisionPadding={12}
        className="w-[340px] max-h-[min(540px,var(--radix-popover-content-available-height))] space-y-3 overflow-y-auto p-3"
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-1.5 text-xs font-medium">
            <ModelIcon
              modelId={previewModelId}
              offeringIcon={trimmedValue || null}
              providerIcon={fallbackProviderIcon}
              modelRole={previewModelRole}
              className="size-4 shrink-0"
            />
            <span className="truncate">{t('admin.iconPicker.title')}</span>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="xs"
            onClick={handleClear}
            className="h-6 gap-1 px-2 text-[11px] text-muted-foreground hover:text-foreground"
          >
            <RotateCcw className="size-3" />
            {inheritLabel || t('admin.iconPicker.autoReset')}
          </Button>
        </div>

        <div className="space-y-1.5">
          <div className="text-[10.5px] font-medium text-muted-foreground">
            {t('admin.iconPicker.brandsGroup')}
          </div>
          <div className="grid grid-cols-5 gap-1">
            {brandPresets.map((preset) => {
              const selected = trimmedValue.toLowerCase() === preset.key;
              const label = locale === 'zh-CN' ? preset.labelZh : preset.labelEn;
              return (
                <button
                  key={preset.key}
                  type="button"
                  onClick={() => handleSelectPreset(preset.key)}
                  title={`${label} (${preset.key})`}
                  className={cn(
                    'flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border px-1 py-1.5 text-center transition-colors',
                    selected
                      ? 'border-primary bg-primary/10 text-foreground'
                      : 'border-transparent hover:border-border/80 hover:bg-accent/70 text-muted-foreground hover:text-foreground',
                  )}
                >
                  <ModelPresetSvg preset={preset.key} className="size-4" />
                  <span className="w-full truncate text-[9.5px] leading-tight">{label}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="text-[10.5px] font-medium text-muted-foreground">
            {t('admin.iconPicker.capabilitiesGroup')}
          </div>
          <div className="grid grid-cols-5 gap-1">
            {capabilityPresets.map((preset) => {
              const selected = trimmedValue.toLowerCase() === preset.key;
              const label = locale === 'zh-CN' ? preset.labelZh : preset.labelEn;
              return (
                <button
                  key={preset.key}
                  type="button"
                  onClick={() => handleSelectPreset(preset.key)}
                  title={`${label} (${preset.key})`}
                  className={cn(
                    'flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border px-1 py-1.5 text-center transition-colors',
                    selected
                      ? 'border-primary bg-primary/10 text-foreground'
                      : 'border-transparent hover:border-border/80 hover:bg-accent/70 text-muted-foreground hover:text-foreground',
                  )}
                >
                  <ModelPresetSvg preset={preset.key} className="size-4" />
                  <span className="w-full truncate text-[9.5px] leading-tight">{label}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5 border-t border-border/70 pt-2.5">
          <div className="flex items-center gap-1 text-[10.5px] font-medium text-muted-foreground">
            <Link2 className="size-3" />
            <span>{t('admin.iconPicker.customUrlLabel')}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Input
              value={urlDraft}
              onChange={(e) => setUrlDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  handleApplyUrl();
                }
              }}
              placeholder={t('admin.iconPicker.customUrlPlaceholder')}
              className="h-7 flex-1 font-mono text-[11px]"
            />
            <Button
              type="button"
              size="xs"
              variant="secondary"
              disabled={!urlValidation?.valid}
              onClick={handleApplyUrl}
              className="h-7 shrink-0 gap-1 px-2 text-[11px]"
            >
              <Check className="size-3" />
              {t('admin.iconPicker.applyUrl')}
            </Button>
          </div>
          {urlDraft.trim() && urlValidation && !urlValidation.valid && (
            <p className="text-[10.5px] text-destructive">
              {t('admin.iconPicker.invalidUrlHint')}
            </p>
          )}
          {urlValidation?.valid && (
            <div className="flex items-center gap-1.5 text-[10.5px] text-muted-foreground">
              <ModelIcon modelId={previewModelId} offeringIcon={urlValidation.normalized} className="size-4" />
              <span className="truncate font-mono">{urlValidation.normalized}</span>
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
