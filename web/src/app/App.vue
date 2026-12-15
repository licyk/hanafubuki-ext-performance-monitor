<script setup lang="ts">
import { onScopeDispose } from "vue";
import * as frame from "@hanafubuki/extension-sdk/frame";
import { monitor } from "./monitor";
import { currentPage } from "./pages";
import Toolbar from "../features/toolbar/Toolbar.vue";
import Floating from "../features/floating/Floating.vue";
import Settings from "../features/settings/Settings.vue";
const page = currentPage();
const model = monitor(frame, frame.locale() ?? navigator.language);
onScopeDispose(model.start());
</script>
<template>
  <Toolbar v-if="page === 'toolbar'" :model="model" />
  <Floating v-else-if="page === 'floating'" :model="model" />
  <Settings v-else :model="model" />
</template>
