<template>
  <div class="item-root" :itemBgType="getItemBgType()">
    <div class="item-top">
      <div class="item-sort-icon" :class="selectMarkDspFlag != 1 || repeatDragFlag ? '' : 'base-hidden-occupy-position'"></div>
      <div class="item-group-name">{{ groupName }}</div>
      <div class="item-setting-icon" v-if="settingDsp" @click="itemSetting()"></div>
      <div class="item-delete-icon" v-if="deleteDsp" @click="itemDelete()"></div>
    </div>
    <div class="item-middle">
      <checkbox
        :chkClass="checkBoxDsp ? 'item-checkbox' : 'item-checkbox-hidden'"
        :chkResult="checkBoxStatus"
        @chkOnChange="(chkVal, isChecked) => checkBoxOnChange(chkVal, isChecked)"
      />
      <template v-if="sortOrderFlag">
        <div
          :class="sortOrderType == systemConstant.SS0025.ASCENDING_ORDER ? 'item-order-up-on' : 'item-order-up-off'"
          @click="sortOrderChange(systemConstant.SS0025.ASCENDING_ORDER)"
        ></div>
        <div
          :class="sortOrderType == systemConstant.SS0025.DESCENDING_ORDER ? 'item-order-down-on' : 'item-order-down-off'"
          @click="sortOrderChange(systemConstant.SS0025.DESCENDING_ORDER)"
        ></div>
      </template>
      <div class="item-title" v-html="itemName"></div>
    </div>
    <div class="item-bottom-width" v-if="widthSettingFlag">
      <template v-for="box in widthBoxes" :key="`${props.itemKey}_${box.key}`">
        <svg class="item-width-box" :widthBoxIndex="box.index" :widthBoxType="box.type" @click="widthSetting(box.index, $event)">
          <rect :fill="box.bg" />
          <rect :stroke="box.borderColor" />
          <path :fill="box.biasColor" />
        </svg>
      </template>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";

export default defineComponent({
  name: "itembox",
});
</script>

<script setup lang="ts">
import { computed, defineEmits, defineProps, onMounted, ref, watch } from "vue";
import checkbox from "@/view/components/checkbox.vue";
import commonConstant from "@/common/constant/commonconstant";
import systemConstant from "@/common/constant/systemconstant";

const UNUSED_AREA_BG = "#FCFCFC";
const UNUSED_AREA_BORDER_COLOR = "#778899";
const UNUSED_AREA_PROHIBIT_BG = "#FCFCFC";
const UNUSED_AREA_BORDER_PROHIBIT_COLOR = "#808080";
const OTHER_USED_AREA_BG = "#808080";
const OTHER_USED_AREA_BORDER_COLOR = "#808080";
const SELECT_USED_AREA_BG = "#F49A55";
const SELECT_USED_AREA_BORDER_COLOR = "#F49A55";
const USED_AREA_BORDER_NONE = "none";
const WIDTH_BOX_TYPE = {
  UNUSED_AREA: 0,
  SELECT_USED_AREA: 1,
  OTHER_USED_AREA: 2,
  UNUSED_AREA_PROHIBIT: 9,
};

/**
 * 外からのパラメータ
 * @property groupName           項目グループ名
 * @property itemName            項目名
 * @property productType         製品区分
 * @property widthSettingFlag    幅設定フラグ 1:幅設定あり 0:幅設定なし
 * @property settingDsp          項目個別設定表示フラグ
 * @property deleteDsp           項目削除表示フラグ
 * @property checkBoxDsp         チェックボックス表示フラグ
 * @property selectMarkUsed      選択マークアイコン使用フラグ
 * @property selectMarkDsp       選択マーク表示フラグ
 * @property appendClass         追加クラス名
 * @property itemKey             項目キー
 * @property itemTileType        項目タイル区分
 * @property itemGroupType       項目グループ区分
 * @property backgroundColorUsed 背景色使用フラグ
 * @property structureType       保持方式区分
 * @property keyWord             検索キーワード(キーワードを変色)
 * @property multiFlag           マルチ項目フラグ
 * @property reservedFlag        システム予約フラグ
 * @property widthOption         12分割の配置情報
 * @property firstFlag           一行中最初の項目
 * @property lastFlag            一行中最後の項目
 * @property sortOrderFlag       ソート設定フラグ
 * @property sortOrderType       ソート種類区分
 * @property itemCategory        項目カテゴリ
 * @property repeatDrag          アイテムは繰り返しドラッグフラグ
 * @property checkBoxStatus      チェックボックス状態
 */
const props = defineProps({
  groupName: String,
  itemName: String,
  productType: String,
  widthSettingFlag: { type: Boolean, default: commonConstant.ITEM_BOX.WIDTH_SETTING_FLAG },
  settingDsp: { type: Boolean, default: commonConstant.ITEM_BOX.SETTINGDSP_FLAG },
  deleteDsp: { type: Boolean, default: commonConstant.ITEM_BOX.DELETEDSP_FLAG },
  checkBoxDsp: { type: Boolean, default: commonConstant.ITEM_BOX.CHECKBOX_DSP },
  selectMarkUsed: { type: Boolean, default: commonConstant.ITEM_BOX.SELECT_MARK_USED },
  selectMarkDsp: { type: Number, default: commonConstant.ITEM_BOX.SELECT_MARK_FLAG },
  appendClass: String,
  itemKey: String,
  itemTileType: Number,
  itemGroupType: Number,
  backgroundColorUsed: { type: Boolean, default: commonConstant.ITEM_BOX.BACKGROUND_COLOR_USED },
  structureType: Number,
  keyWord: String,
  multiFlag: Number,
  reservedFlag: Number,
  repeatDragFlag: { type: Boolean, default: commonConstant.ITEM_BOX.REPEAT_DRAG_FLAG },
  widthOption: Object,
  firstFlag: Boolean,
  lastFlag: Boolean,
  sortOrderFlag: { type: Boolean, default: commonConstant.ITEM_BOX.SORT_ORDER_FLAG },
  sortOrderType: Number,
  itemCategory: Number,
  checkBoxStatus: { type: Boolean, default: commonConstant.ITEM_BOX.CHECKBOX_STATUS },
});

const emit = defineEmits([
  "operateClick",
  "widthSetting",
  "sortOrderClick",
  "checkBoxOnChange",
]);

const selectMarkDspFlag = ref(0);

onMounted(() => {
  initData();
});

watch([props], () => {
  initData();
}, { deep: true });

const initData = () => {
  selectMarkDspFlag.value = props.selectMarkDsp == null ? 0 : props.selectMarkDsp;
};

const widthBoxes = computed(() => {
  return Array.from({ length: commonConstant.WIDTH_BOX_MAX }, (_, index) => {
    const item = props.widthOption?.[index];
    const itemKey = item?.itemKey;
    const blankBeforeItemKey = item?.blankBeforeItemKey;
    const blankAfterItemKey = item?.blankAfterItemKey;
    let bg = UNUSED_AREA_BG;
    let borderColor = UNUSED_AREA_BORDER_COLOR;
    let biasColor = USED_AREA_BORDER_NONE;
    let type = WIDTH_BOX_TYPE.UNUSED_AREA;
    if (itemKey === props.itemKey) {
      bg = SELECT_USED_AREA_BG;
      borderColor = SELECT_USED_AREA_BORDER_COLOR;
      type = WIDTH_BOX_TYPE.SELECT_USED_AREA;
    } else if (itemKey) {
      bg = OTHER_USED_AREA_BG;
      borderColor = OTHER_USED_AREA_BORDER_COLOR;
      type = WIDTH_BOX_TYPE.OTHER_USED_AREA;
    } else if (blankBeforeItemKey || blankAfterItemKey) {
      bg = UNUSED_AREA_PROHIBIT_BG;
      borderColor = UNUSED_AREA_BORDER_PROHIBIT_COLOR;
      biasColor = UNUSED_AREA_BORDER_PROHIBIT_COLOR;
      type = WIDTH_BOX_TYPE.UNUSED_AREA_PROHIBIT;
    }
    return { key: `${props.itemKey}_${index}`, index, type, bg, borderColor, biasColor };
  });
});

const itemSetting = () => {
  emit("operateClick", commonConstant.ITEM_BOX_CLICK_TYPE.ITEM_SETTING);
};

const itemDelete = () => {
  emit("operateClick", commonConstant.ITEM_BOX_CLICK_TYPE.ITEM_DELETE);
};

const getItemBgType = () => {
  if (!props.backgroundColorUsed) {
    return 0;
  }
  if (props.itemTileType == systemConstant.SS0009.BLANK) {
    return 9;
  }
  if (props.multiFlag == 1) {
    return 8;
  }
  return props.itemGroupType ?? 0;
};

const widthSetting = (colIndex: any, event: any) => {
  const currentTarget = event.currentTarget;
  const widthBoxType = currentTarget.getAttribute("widthBoxType");
  if (widthBoxType == WIDTH_BOX_TYPE.OTHER_USED_AREA || widthBoxType == WIDTH_BOX_TYPE.UNUSED_AREA_PROHIBIT) {
    return;
  }
  const widthOptionNew = JSON.parse(JSON.stringify(props.widthOption));
  const newWidth = colIndex + 1;
  emit("widthSetting", widthOptionNew, newWidth);
};

const sortOrderChange = (sortOrderType: any) => {
  if (props.sortOrderType != sortOrderType) {
    emit("sortOrderClick", sortOrderType);
  }
};

const checkBoxOnChange = (chkVal: any, isChecked: any) => {
  emit("checkBoxOnChange", chkVal, isChecked);
};
</script>
