# Windows client behavior inventory

[English](#english) · [Português (Brasil)](#português-brasil)

## English

This inventory tracks **478 test declarations in 65 groups**. Their names capture intent, with platform details adapted. They are neither executable tests nor proof of parity. Keep platform-specific implementations out of this list.

To close an item, reproduce the trigger and failure condition. Record expected and observed results, link the executable test and evidence in the PR, then check the box. Keep each case ID stable. If there is no direct equivalent, document the decision and provide an alternative guarantee. Skips, missing tests and early returns do not count as passes.

Use the [parity contract](PARIDADE.md). Preserve IDs when combining cases in a parameterized test.

## Português (Brasil)

### Inventário de comportamentos do cliente Windows

Este inventário acompanha **478 declarações de teste em 65 grupos**. Os identificadores descrevem a intenção de origem, com nomes de plataforma adaptados. Não são testes executáveis nem prova de equivalência. Não importar implementações específicas de outro sistema.

Para fechar um item, reproduza o estímulo e a condição de falha, registre o resultado esperado e o observado, vincule teste executável e evidência no PR e marque o item com [x]. O código de cada caso é estável. Uma regra sem equivalente direto precisa de decisão documentada e de uma garantia substituta. Não conte como sucesso um teste ignorado, ausente ou que retorna cedo.

Use o [contrato de paridade](PARIDADE.pt-BR.md). Preserve os identificadores mesmo ao agrupar vários casos no mesmo teste parametrizado.

## A — Setup, tray and configuration / Instalação, bandeja e configuração

### TaskbarActivity

- [ ] W001 · `connectedRestingLabelWithClosedMicShowsIdleTemplate`
- [ ] W002 · `openMicShowsListeningEvenBeforeBrainUpdatesLabel`
- [ ] W003 · `tasksKeepTheirStatusWithTheMicClosed`
- [ ] W004 · `pausedTaskKeepsItsLabelAndReflectsWhetherTheMicIsOpen`

### OnboardingAccessibility

- [ ] W005 · `onboardingTextMeetsAAContrastInLightAndDark`
- [ ] W006 · `heroTextAndControlsStandOut`
- [ ] W007 · `everyOnboardingScreenGivesVoiceOverLabelsAndHints`
- [ ] W008 · `skipIsNeverOfferedOnTheDisclosureOrPermissions`
- [ ] W009 · `theDisclosureShownIsTheDisclosureTextWordForWord`
- [ ] W010 · `theAgentPageOffersSignedInAccountsBeforeManualSetup`

### OnboardingManualProviders

- [ ] W011 · `everyKeyProviderCanBeConfiguredManuallyInOnboarding`
- [ ] W012 · `configureManuallyOffersDeepSeek`
- [ ] W013 · `everyManualChoiceIsAKnownProvider`

### OnboardingModelChange

- [ ] W014 · `aChangeRestartsTheAppsBrainReconnectsAnOtherOneAndOnFirstRunDoesNothing`
- [ ] W015 · `pickingAModelInOnboardingAppliesItToTheRunningBrain`
- [ ] W016 · `onFirstRunAModelChangeConnectsNothing`
- [ ] W017 · `spokenRepliesStayOffForUpgradingUsersAndKeepAnExplicitChoice`
- [ ] W018 · `liveVoiceIsOptInLikeSpokenReplies`
- [ ] W019 · `anInjectedStoreIsTheOnlyOneTheStateReadsAndWrites`
- [ ] W020 · `demoLineDoesNotPromiseNothingLeavesTheMac`

### PopoverLayout

- [ ] W021 · `commandBoxGrowsToFitThenScrollsWithinTheScreenAndShrinks`

### ShotsSettings

- [ ] W022 · `shotsNeverWriteTheUsersSettings`

### BrainProcess

- [ ] W023 · `notInstalledSaysWhatToRun`
- [ ] W024 · `brainThatExitsIsExplained`
- [ ] W025 · `userRunBrainGetsNoKeys`
- [ ] W026 · `startsTheRepoBrainAndStopsIt`
- [ ] W027 · `credentialManagerKeyReachesTheChildOnly`
- [ ] W028 · `ownerTokenGoesOnlyToTheBrainWeStarted`
- [ ] W029 · `changedKeyRestartsOurBrain`
- [ ] W030 · `voiceSettingsReachTheBrainAndRestartIt`
- [ ] W031 · `brainExitsWhenTheAppGoesAway`
- [ ] W032 · `roundTripOnATestService`
- [ ] W033 · `keysSkipsMissingAndEmpty`

### CredentialManagerDraft

- [ ] W034 · `failedKeyReplacementKeepsTheDraftForRetry`
- [ ] W035 · `whitespaceIsNotSentToCredentialManager`

### PermissionAdvance

- [ ] W036 · `pendingPermissionAdvanceDoesNotSkipAnotherPage`
- [ ] W037 · `revokedPermissionDoesNotAdvanceThePage`
- [ ] W038 · `stillGrantedPermissionAdvancesOnceTheDelayFinishes`

### ProcessIdentity

- [ ] W039 · `ownProcessHasAStableIdentity`
- [ ] W040 · `exitedProcessHasNoIdentity`

### AgentAccounts

- [ ] W041 · `signedInSignedOutAndMissing`
- [ ] W042 · `everyStatusCommandAndItsAnswer`
- [ ] W043 · `aHangingCLITimesOutAndDoesNotHoldUpTheOthers`
- [ ] W044 · `aTimeoutStopsTheWholeProcessGroup`
- [ ] W045 · `aChildLeftBehindAfterANormalExitIsStoppedToo`
- [ ] W046 · `exitCodesAndOutputComeBack`
- [ ] W047 · `theChildGetsNoKeysAndATrustedPath`
- [ ] W048 · `untrustedOrRelativeCandidatesAreNeverRun`
- [ ] W049 · `classifyKeepsOnlyACategory`
- [ ] W050 · `claudeLeadsToAnAPIKeyNotItsPlan`

### BrainLaunch

- [ ] W051 · `providerSpecUsesModelOrDefault`
- [ ] W052 · `brainGetsTheSelectedProvidersKeyNotEveryKey`
- [ ] W053 · `childEnvironmentCarriesKeysAndOnlyTheirNames`
- [ ] W054 · `ownerTokenIsFreshAndOnlyInTheChildEnvironment`
- [ ] W055 · `keyFingerprintChangesWithTheKey`
- [ ] W056 · `externalBrainNoteSaysKeysStayInTheApp`
- [ ] W057 · `redactScrubsKeysAndTokenShapes`
- [ ] W058 · `demoModelAlwaysGetsADryRun`
- [ ] W059 · `onlyLocalURLsAreStarted`
- [ ] W060 · `prefersRecordedVenvThenVenvNextToTheApp`
- [ ] W061 · `prefersTheBrainBundledInTheApp`
- [ ] W062 · `aDamagedBundledBrainAsksForAFreshDownload`
- [ ] W063 · `theBundledBrainGetsTheVoiceArgumentsToo`
- [ ] W064 · `voiceSettingsBecomeServeArguments`
- [ ] W065 · `disclosureSaysVoiceStaysLocalOnlyWhenTheBrainReportsIt`
- [ ] W066 · `passesTheSpeechToTextChoice`
- [ ] W067 · `fallsBackToUvThenExplains`
- [ ] W068 · `explainsCommonFailuresInPlainWords`

### BrainURL

- [ ] W069 · `brainURLRejectsInvalidWebSockets`
- [ ] W070 · `brainURLAcceptsLocalAndSecureRemoteWebSockets`

### ProviderPlan

- [ ] W071 · `providerIsKeyFreeNotScriptedAndNotTheDefault`
- [ ] W072 · `findsCodexInUsualFoldersThenAbsolutePathOnly`
- [ ] W073 · `relativeEmptyAndCurrentFolderPathEntriesNeverRun`
- [ ] W074 · `ownershipRule`
- [ ] W075 · `trustedExecutableOnDisk`
- [ ] W076 · `loginStatusGetsATrimmedEnvironment`
- [ ] W077 · `loginStatusBecomesACategory`

### KeyCheck

- [ ] W078 · `everyKeyProviderHasAFreeCheckWithTheKeyInAHeader`
- [ ] W079 · `verdicts`
- [ ] W080 · `noRequestForAProviderWithoutKey`
- [ ] W081 · `anAllowedCustomBaseURLIsCheckedThere`
- [ ] W082 · `aBaseURLTheBrainWouldRefuseNeverGetsTheKey`
- [ ] W083 · `theBrainsRuleForBaseURLs`
- [ ] W084 · `theBaseURLIsReadLikeTheBrainReadsIt`

### ModelChoice

- [ ] W085 · `demoSaysPlainlyThatItNeverActs`
- [ ] W086 · `demoWithCodexSignedInOffersTheProviderPlan`
- [ ] W087 · `chatGPTPlanIsOfferedOnlyWithAChatGPTSignIn`
- [ ] W088 · `demoWithASavedKeyOffersThatProvider`
- [ ] W089 · `missingKeyWithCodexSignedInOffersTheProviderPlan`
- [ ] W090 · `missingKeyWithoutCodexPointsAtSettings`
- [ ] W091 · `aWorkingModelGetsNoOffer`
- [ ] W092 · `savingAKeyLeavesTheDemoModel`
- [ ] W093 · `turningTheProviderPlanOffNeverGoesBackToDemo`

### OnboardingFlow

- [ ] W094 · `threeStepsThenAnOptionalPractice`
- [ ] W095 · `continueStopsAtTheDisclosureUntilConsent`
- [ ] W096 · `nothingCanBeSentBeforeConsentFromAnyPathOrStep`
- [ ] W097 · `skipNeverSkipsConsentOrThePermissionCheck`
- [ ] W098 · `allowedPermissionsAreNotAskedAgain`
- [ ] W099 · `walkedFlowPassesEveryGate`
- [ ] W100 · `finishingNeedsConsentAndThePermissionsPage`
- [ ] W101 · `changingTheAgentAfterConsentBlocksSendingUntilAskedAgain`
- [ ] W102 · `backGoesToEveryEarlierPage`
- [ ] W103 · `aRelaunchResumesWhereTheFirstRunLeftOff`
- [ ] W104 · `permissionsFoldAllowedAndOpenTheFirstMissing`

### SystemShortcuts

- [ ] W105 · `readsTheInputSourceShortcutsWindowsHolds`
- [ ] W106 · `aPCThatNeverChangedThemHasTheWindowsDefaults`
- [ ] W107 · `aDisabledOrMovedShortcutIsNotHeld`
- [ ] W108 · `onlyKeyboardsCountAsInputSources`
- [ ] W109 · `oneKeyboardKeepsControlSpace`
- [ ] W110 · `aSavedControlSpaceMovesOnceAndSaysSo`
- [ ] W111 · `aSavedControlSpaceStaysWhereWindowsDoesNotHoldIt`
- [ ] W112 · `neverSavedGetsTheNewDefaultWithoutANotice`
- [ ] W113 · `aSavedOtherShortcutIsLeftAlone`
- [ ] W114 · `keyAnswersAreRememberedBrieflyAndClearedOnSave`
- [ ] W115 · `severalKeyboardsMoveTheDefaultTalkShortcut`

## B — Session, safety and human priority / Sessão, segurança e prioridade humana

### Client

- [ ] W116 · `sessionsCaptureAndTapByDefaultAndBlankFramesHoldNoPixels`
- [ ] W117 · `frameMetaSaysWhenThePixelsWereCapturedNeverAfterTs`
- [ ] W118 · `wireModeCannotUpgradeInput`
- [ ] W119 · `elementCommandsAreRefusedOutsideTheTargetApp`
- [ ] W120 · `driveTypeIntoElementNeverSendsKeysToAnotherApp`
- [ ] W121 · `fastPathLineNeverFallsBackToAClickAtTheCentre`
- [ ] W122 · `backgroundTypeIntoElementKeepsItsKeyFallback`
- [ ] W123 · `dryRunSessionChecksElementsAgainstItsTarget`
- [ ] W124 · `failedChordReleasesPostedModifier`
- [ ] W125 · `sessionDefaultsAreBackgroundScreenAndConfirm`
- [ ] W126 · `driveOnTheWholeScreenMayClickAnyWindow`
- [ ] W127 · `driveRefusesPressesOffTheTargetWindows`
- [ ] W128 · `clickStackCountsWindowsOnEveryLayer`
- [ ] W129 · `driveRefusesClicksUnderAnotherAppsFloatingPanel`
- [ ] W130 · `offTargetNamesTheFirstWindowUnderThePoint`
- [ ] W131 · `localNoteIsLoggedNotSent`
- [ ] W132 · `credentialManagerInsertOnlyWhenMissing`
- [ ] W133 · `stopCancelsWaitAndQueue`
- [ ] W134 · `dryRunPlansButPostsNothing`
- [ ] W135 · `dryRunTracksAndReleasesHeldInput`
- [ ] W136 · `aStopLetsGoWhereTheButtonWentDown`
- [ ] W137 · `aReleaseLineStillLetsGoWhereThePointerIs`
- [ ] W138 · `pointerCommandWithoutFrameFails`
- [ ] W139 · `nonInputCommandsAreAcknowledgedAsNoop`
- [ ] W140 · `tapReducesSyntheticEvents`
- [ ] W141 · `tapInterruptsWhileBusyAndEscTwiceKills`
- [ ] W142 · `tapIgnoresRepeatedModifierStateButNotARealPress`
- [ ] W143 · `firstMicrophoneClickRequestsAccessAndUpdatesStatus`
- [ ] W144 · `existingMicrophoneDecisionOpensSettingsAndRefreshes`
- [ ] W145 · `convertsTo24kMonoPCM16`
- [ ] W146 · `chunksAre40msLittleEndian`
- [ ] W147 · `levelFollowsLoudness`
- [ ] W148 · `micStreamerHandlesGeneratedBuffersWithoutTheMic`
- [ ] W149 · `frameGateFindsChangedRegion`
- [ ] W150 · `frameGateSeesAFewTypedCharacters`
- [ ] W151 · `cropRegionMapsCommandsBackToTheScreen`
- [ ] W152 · `flightArcsUpAndLandsOnTarget`
- [ ] W153 · `labelsMapToBuddyStates`
- [ ] W154 · `confirmationCountsDownPausesOnHoverAndTimesOutToNo`
- [ ] W155 · `confirmWaitUsesTheShorterOfBrainAndSettings`
- [ ] W156 · `leavingTheWaitingStateAnswersNoOnce`
- [ ] W157 · `bubbleTypesOnThenFades`
- [ ] W158 · `keyboardLayoutResolvesNamedKeysToFixedCodes`
- [ ] W159 · `keyboardLayoutResolvesShiftedAndOptionPunctuationOverKeypad`
- [ ] W160 · `keyboardLayoutResolvesFromBackgroundQueueWithoutCrash`
- [ ] W161 · `axTypeWaitsForAsyncChromiumSelectedTextInsteadOfDuplicating`
- [ ] W162 · `axTypeAcceptsNormalizedContentEditableAXValue`
- [ ] W163 · `axTypeAcceptsNBSPNormalizationAndSecureFieldsWithoutFallback`
- [ ] W164 · `axTypeRequiresCountIncreaseWhenAppendingDuplicateTextViaAXValue`

### FlightDispatch

- [ ] W165 · `clickRunsWhileTheCompanionIsStillFlying`
- [ ] W166 · `gateStartFliesToTheTargetAndPostsNothing`
- [ ] W167 · `aPreviewLandsWithNoClickRipple`
- [ ] W168 · `aPreviewThatWillNotRunGoesBack`
- [ ] W169 · `theLineItselfStillFliesAndRipples`
- [ ] W170 · `elementActionRunsWhileTheCompanionIsStillFlying`
- [ ] W171 · `stopBeforeTheActionReportsCancelsIt`
- [ ] W172 · `stopWhileTheActionIsQueuedPostsNothing`
- [ ] W173 · `everyStopPathDropsTheQueuedAction`

### PlanningTakeover

- [ ] W174 · `stopPendingPlanningBeforeTheFirstCommand`
- [ ] W175 · `takeoverUsesTheExistingInputThresholdAndStopsLateCommands`
- [ ] W176 · `typingDuringGuideBackgroundOrConfirmationDoesNotCancelTheTask`

### Disclosure

- [ ] W177 · `firstRunTextNamesTheProvider`
- [ ] W178 · `voiceThatStaysOnTheMacIsNotListedAsSent`
- [ ] W179 · `localVoiceWorksWithConsentAndNamedCompanies`
- [ ] W180 · `localVoiceAndMemoryBothShow`
- [ ] W181 · `firstRunMentionsMemoryOnlyWhenOn`
- [ ] W182 · `recipientsAreEveryCompanyThatGetsData`
- [ ] W183 · `firstRunNamesTheLiveModelOnlyWhileLiveIsOn`
- [ ] W184 · `chatGPTPlanNamesOpenAIWithoutAKey`
- [ ] W185 · `switchingToDeepSeekAsksAgainAndNamesIt`
- [ ] W186 · `liveOnAddsGoogleAndAsks`
- [ ] W187 · `switchingBackToAnAcceptedCompanyDoesNotAsk`
- [ ] W188 · `demoToOpenAIAsks`
- [ ] W189 · `nonLoopbackOllamaIsNotThisMac`
- [ ] W190 · `consentLoadsTheSetOrMigratesTheOldFlag`
- [ ] W191 · `routedModelsNameTheModelsCompany`
- [ ] W192 · `idleIndicatorSaysSharedWhenYouAsk`
- [ ] W193 · `indicatorSaysWhatAndToWhom`
- [ ] W194 · `sessionCreateCarriesCaptureAndConfirmations`

### MappingAndPlan

- [ ] W195 · `frameSizeCapsLongEdge`
- [ ] W196 · `toGlobalAndBack`
- [ ] W197 · `secondaryDisplayWithNegativeOrigin`
- [ ] W198 · `planClickAndDouble`
- [ ] W199 · `planPressWithHeldModifier`
- [ ] W200 · `holdMouseMakesMoveADrag`
- [ ] W201 · `releaseAllAtThePressPointDragsBackThenLetsGoThere`
- [ ] W202 · `typeChunksAt20UTF16Units`
- [ ] W203 · `scrollDirection`

### Parser

- [ ] W204 · `numericBounds`
- [ ] W205 · `basicVerbs`
- [ ] W206 · `lenientForms`
- [ ] W207 · `proseIsIgnored`
- [ ] W208 · `rejections`
- [ ] W209 · `streamingLineParser`
- [ ] W210 · `keys`

### PointerTolerance

- [ ] W211 · `standardIsTheDefaultAndEqualsTheOldRule`
- [ ] W212 · `standardCountsEventsAtAnyDistance`
- [ ] W213 · `sensitiveStopsOnTwoEvents`
- [ ] W214 · `assistiveIgnoresDriftBelow48Points`
- [ ] W215 · `onlyMotionChangesClicksKeysAndEscStillStop`
- [ ] W216 · `backgroundKeepsStandard`

### ProtocolSpec

- [ ] W217 · `everySpecExampleDecodesIntoItsRustType`
- [ ] W218 · `clientPayloadsEncodeOnlySpecKeys`

### Protocol

- [ ] W219 · `envelopeRoundTrip`
- [ ] W220 · `decodeBrainCommands`
- [ ] W221 · `taskUpdatedAcceptsIntIDsAndStringNotes`
- [ ] W222 · `nackAndResultsEncode`
- [ ] W223 · `labelKnownValues`
- [ ] W224 · `jsonValueNumbersStayIntegers`
- [ ] W225 · `mediaFrameRoundTripBigEndian`

### Safety

- [ ] W226 · `sessionClockPlacesHostTimesOnItsOwnClock`
- [ ] W227 · `escapeTwiceWithinOneSecond`
- [ ] W228 · `arbiterIgnoresOwnTaggedEvents`
- [ ] W229 · `arbiterInterruptsOnUserInputOnlyWhenBusy`
- [ ] W230 · `flagsChangedWithoutAStateChangeDoesNotInterrupt`
- [ ] W231 · `realModifierPressOrReleaseStillTakesOver`
- [ ] W232 · `modifierHeldBeforeTheRunThenReleasedTakesOver`
- [ ] W233 · `ownTaggedModifierEventsDoNotMoveTheKnownState`
- [ ] W234 · `flagsChangedWithoutKnownStateStillInterrupts`
- [ ] W235 · `smallMouseJitterDoesNotInterrupt`
- [ ] W236 · `escapeTwiceKillsEvenWhenIdle`
- [ ] W237 · `staleTargets`
- [ ] W238 · `heartbeatsNeverMakeACommandStale`

### SeenCommands

- [ ] W239 · `aCommandDeliveredAgainIsNotTakenTwice`
- [ ] W240 · `aNewSessionNumbersFromOneAgain`
- [ ] W241 · `memoryIsBoundedOldestFirst`

## C — Screen, navigation and accessibility / Tela, navegação e acessibilidade

### AXSearch

- [ ] W242 · `targetSetButNotFoundReadsNoApp`
- [ ] W243 · `boundTargetThatExitedReadsNoApp`
- [ ] W244 · `boundTargetWinsOverName`
- [ ] W245 · `stateReportsNoOtherFrontmostAppWhileATargetIsSet`
- [ ] W246 · `secureFieldsAreNeverListed`

### ApplicationNames

- [ ] W247 · `exactLocalizedNameResolvesOnlyOneBundle`
- [ ] W248 · `localizedNameNeverMatchesAnotherAppsBundle`
- [ ] W249 · `ambiguousIdentityIsRefusedNotHandedToATranslation`
- [ ] W250 · `privateModeOpensTheSharedAppByItsLocalizedOrBundleName`
- [ ] W251 · `privateModeRefusesOtherAppsByLocalizedOrBundleName`
- [ ] W252 · `openingByLocalizedNameNeverChangesTheSharedApp`

### BackgroundSelectAll

- [ ] W253 · `onlyAnExactSelectAllWithoutHeldInputMatches`
- [ ] W254 · `replacingIdenticalTextNeverAppends`
- [ ] W255 · `elementReplacementChecksTheTargetAndUsesValueWithoutAppending`
- [ ] W256 · `changedProcessFocusValueOrRangeRefusesTheWrite`
- [ ] W257 · `ignoredSelectionOrWriteIsNeverRetriedAsAnAppend`
- [ ] W258 · `stopAndInterveningCommandsDiscardTheSelection`
- [ ] W259 · `secureValueIsNeverRead`

### CaptureStart

- [ ] W260 · `reportsOneActionableErrorPerFailureAndAllowsRetry`
- [ ] W261 · `distinguishesMissingSelectionFromOtherCaptureFailures`
- [ ] W262 · `ignoresLateFailureAfterReplacementOrClose`

### FrameGateDrift

- [ ] W263 · `reportsGradualChangesAgainstTheLastChangedFrame`

### KeysEndToEnd

- [ ] W264 · `demoThenRealProviderThroughTheCredentialManager`

### Mask

- [ ] W265 · `shadowPointerAndEverythingElseAreMaskedInTheAppCrop`
- [ ] W266 · `shadowPointerAndEverythingElseAreMaskedInTheFullFrame`
- [ ] W267 · `noWindowInTheFrameMeansNoFrame`
- [ ] W268 · `aWindowFourPointsOffTheGuardsGeometryLightsAStrip`

### TransientTargetsEndToEnd

- [ ] W269 · `anOpenPopoverIsTargetedFirst`
- [ ] W270 · `anOpenMenuIsTargetedFirst`

### CapturePlan

- [ ] W271 · `screenModeCapturesTheWholeDisplay`
- [ ] W272 · `capturableTargetAppIsCapturedAlone`
- [ ] W273 · `uncapturableTargetAppCapturesNothing`
- [ ] W274 · `clientCaptureFlagResolution`
- [ ] W275 · `maskKeepsOnlyTheTargetWindowsOnThisDisplay`
- [ ] W276 · `capturableMatchesThePidNotTheName`
- [ ] W277 · `captureStopsWhenTheBoundProcessExitsOrItsPidIsReused`
- [ ] W278 · `cropRegionIsTheMaskedWindowsPlusPadding`
- [ ] W279 · `offWindowFindsGapAndPaddingPoints`
- [ ] W280 · `offWindowRefusesPointsCoveredByAnotherApp`
- [ ] W281 · `maskWorksOnAFrameCroppedToTheApp`

### ElementContext

- [ ] W282 · `sheetsDialogsAndAlertsAreDialogsButTitledGroupsAreNot`
- [ ] W283 · `dialogTextIsTitleThenTextsOnOneCappedLine`
- [ ] W284 · `nameFallsBackToHelp`
- [ ] W285 · `unnamedElementsInheritTheNearestNamedAncestorButNotAWindowTitle`
- [ ] W286 · `clientStateCarriesTheFocusAndItsDialog`

### ElementTable

- [ ] W287 · `elementLinesParseLikeThePythonGrammar`
- [ ] W288 · `elementCommandsPlanNoOSEvents`
- [ ] W289 · `staleCheckComparesRoleNameAndFrame`
- [ ] W290 · `tableListsActionableFirstInReadingOrderAndCaps`
- [ ] W291 · `storeKeepsTheLastTables`
- [ ] W292 · `wireShapes`

### OpenCommand

- [ ] W293 · `parses`
- [ ] W294 · `resolvesFoldersAndApps`
- [ ] W295 · `refusesFilesMissingThingsAndTraversal`

### TransientTargets

- [ ] W296 · `containersThatOpenOnTopHaveALayer`
- [ ] W297 · `anOpenPopoverIsListedBeforeTheWindowBehindIt`
- [ ] W298 · `theCapNeverCutsAnOpenMenuForControlsBehindIt`
- [ ] W299 · `disabledItemsInAMenuStillComeBeforeTheWindow`
- [ ] W300 · `layerTravelsOnTheWireAndIsOmittedWhenNil`
- [ ] W301 · `aPopoverInADialogWindowKeepsTheDialogText`
- [ ] W302 · `aPopoverInAPlainWindowOrAMenuOfTheAppHasNoDialogText`
- [ ] W303 · `aMenuInASheetTakesTheNearestDialog`

## D — Voice, text and continuity / Voz, texto e continuidade

### LiveReconnectFailure

- [ ] W304 · `liveTurnsOffWhenTheBrainFailsToStartOnReconnect`
- [ ] W305 · `aFailedBrainStartWithoutLiveChangesNoLiveState`

### SpeechModels

- [ ] W306 · `installReportsProgressAndHandsBackTheReadyModel`
- [ ] W307 · `aRejectedHashIsShownAndNothingIsSelected`
- [ ] W308 · `cancelStopsTheToolAndTheModelIsMissing`

### DiscreteMicrophone

- [ ] W309 · `discreteMicKeepsTheFirstInputChannel`

### InstantClient

- [ ] W310 · `webAndDraftUseOnlyTheWorkspace`
- [ ] W311 · `backgroundLinksRouteToTheHandlerWithoutActivatingIt`
- [ ] W312 · `privateLinksRequireTheBoundBrowser`
- [ ] W313 · `invalidLinksNeverReachTheWorkspace`
- [ ] W314 · `mustDenySchemesNeverReachTheWorkspace`
- [ ] W315 · `openFollowsTheMode`
- [ ] W316 · `afterABackgroundOpenKeysGoToThatApp`
- [ ] W317 · `copyPutsThePictureOnTheClipboardOnlyWhenActing`
- [ ] W318 · `aTargetAppSessionOpensOnlyItsTarget`
- [ ] W319 · `instantLinesParseOnTheClient`
- [ ] W320 · `takeoverUsesTheToleranceInDriveAndDryRunOnly`
- [ ] W321 · `tapReadsThePointerLocation`

### SpokenReply

- [ ] W322 · `onDeviceVoiceRendersTheReply`

### CommandBox

- [ ] W323 · `notchIsTheStripBetweenTheTwoTopAreas`
- [ ] W324 · `commandBoxFloatsWhenTheIconIsHiddenOrUnderTheNotch`
- [ ] W325 · `floatingBoxSitsCentredUnderTheTaskbar`
- [ ] W326 · `onA1920x1080DisplayTheBoxStaysUnderTheTaskbar`
- [ ] W327 · `onARestrictedDisplayTheBoxStaysClearOfTheReservedAreaAndTaskbar`
- [ ] W328 · `withASecondDisplayAboveTheMainOneTheBoxOpensOnTheOneWithThePointer`
- [ ] W329 · `openShortcutDefaultsToConfiguredKeysAndKeepsAnExplicitNone`
- [ ] W330 · `defaultOpenShortcutIsFreeOnAMacWithFiveKeyboardLayouts`
- [ ] W331 · `openShortcutClashesAreSaidPlainly`
- [ ] W332 · `everyPersonalAssistWinShortcutNeedsItsOwnKeys`

### LiveProtocol

- [ ] W333 · `liveEventsDecodeFromTheBrain`
- [ ] W334 · `axResultEncodesElementsInFramePixels`
- [ ] W335 · `appNeverStartsTheQwenStubOrTheFake`
- [ ] W336 · `readsTheSpeechModelTool`
- [ ] W337 · `aFailedSpeechModelRemovalShowsTheToolsReason`
- [ ] W338 · `sessionCreateAdvertisesLiveCapabilities`
- [ ] W339 · `voiceFramesRoundTrip`
- [ ] W340 · `liveStartAsksForVoiceOnlyWhenTold`

### SpeechInstall

- [ ] W341 · `nothingDownloadsUntilPickedThenProgressThenReady`
- [ ] W342 · `aHashMismatchFailsAndCanBeRetried`
- [ ] W343 · `aDownloadThatStopsEarlyIsAFailure`
- [ ] W344 · `cancelLeavesTheModelMissing`
- [ ] W345 · `unknownModelsAndLinesAreIgnored`
- [ ] W346 · `theDefaultIsTheBrainsDefault`

## E — Guidance and drawing / Guia e desenho

### DrawClient

- [ ] W347 · `drawLinesAreShownAndAcknowledged`
- [ ] W348 · `drawLinesRunInEveryModeAndPostNothing`
- [ ] W349 · `neverOverAPasswordField`
- [ ] W350 · `limitsOnScreen`
- [ ] W351 · `pausedDrawingRefusesAndTellsTheBrain`
- [ ] W352 · `escOnceClearsDrawingsAndTheBrainHearsIt`
- [ ] W353 · `aClickOnTheOutlineDismissesButTheInsideStaysClickThrough`
- [ ] W354 · `answerCardMarkdownHasNoLiveLinks`
- [ ] W355 · `drawnWordsCarryThePersonalAssistWinMark`
- [ ] W356 · `movedIsSentOncePerDrawingAfterItSettles`
- [ ] W357 · `capabilitiesSayWhatTheClientDraws`
- [ ] W358 · `hidingDrawingsFromTheModelReachesTheCaptureFilter`
- [ ] W359 · `theCompanionFollowsThePen`
- [ ] W360 · `drawLayerRendersOffscreen`

### GuideEndToEnd

- [ ] W361 · `whereDoISearchPointsAtTheSearchField`

### Guide

- [ ] W362 · `everyActingCommandIsRefusedInGuideMode`
- [ ] W363 · `guideNeverOpensAnApp`
- [ ] W364 · `showingCommandsRunInGuideAndPostNothing`
- [ ] W365 · `guideSessionRefusesAClickLineFromTheWire`
- [ ] W366 · `marksUseTheFrameMapping`
- [ ] W367 · `companionLandsHoldsAndInkFades`
- [ ] W368 · `escapeClearsInkAndStopsSpeech`
- [ ] W369 · `sayLinesAreSpokenInDryRunAndBackgroundWithoutACloudKey`
- [ ] W370 · `liveSessionsDoNotDoubleSpeak`
- [ ] W371 · `cloudVoiceStreamsAndStartsOnTheFirstChunk`
- [ ] W372 · `stopCancelsCloudPlayback`
- [ ] W373 · `cloudErrorsFallBackAndNeverShowTheKey`

### Draw

- [ ] W374 · `everyShapeParses`
- [ ] W375 · `linksBecomePlainText`
- [ ] W376 · `drawnWordsNeverAskForASecret`
- [ ] W377 · `noSystemMarksAndNoInvisibleColours`
- [ ] W378 · `proseStaysProse`
- [ ] W379 · `linesAreChecked`
- [ ] W380 · `drawLinesAreGuideSafeAndPlanNothing`
- [ ] W381 · `tooManyOnScreenPushesOutTheOldestNotKept`
- [ ] W382 · `keptDrawingsAreCapped`
- [ ] W383 · `sameIdReplaces`
- [ ] W384 · `eraseDismissMoveAndExpire`
- [ ] W385 · `fadeAndDrawOn`
- [ ] W386 · `panelsCoverEachDisplayInDesktopCoordinates`
- [ ] W387 · `aDrawingOnTheSeamIsDrawnByBothPanels`
- [ ] W388 · `retinaFramesOfASecondaryDisplayLandOnIt`
- [ ] W389 · `elementShapesFollowTheElement`
- [ ] W390 · `arrowsCurveUpAndSmoothPathsPassThroughTheirPoints`
- [ ] W391 · `cardsStayOnTheDisplay`
- [ ] W392 · `colours`
- [ ] W393 · `drawingsAreInTheFramesByDefault`
- [ ] W394 · `hidingThemKeepsThemOutOfEveryFrame`
- [ ] W395 · `shortAnswerIsOneParagraph`
- [ ] W396 · `longAnswerKeepsItsStructure`
- [ ] W397 · `historyWords`

### GuideParser

- [ ] W398 · `pointLines`
- [ ] W399 · `inkLines`
- [ ] W400 · `onlyShowingLinesAreGuideSafe`
- [ ] W401 · `showLinesPlanNoEvents`
- [ ] W402 · `scriptedProviderMayGuide`

## F — Tasks, memory and routines / Tarefas, memória e rotinas

### CompanionRecovery

- [ ] W403 · `aLostConnectionRetriesByItselfThenSaysItGaveUp`
- [ ] W404 · `comingBackSaysSo`
- [ ] W405 · `aSessionRefusedBeforeItOpenedDoesNotLoop`
- [ ] W406 · `aSessionClosedOnPurposeDoesNotRecover`
- [ ] W407 · `aLongErrorFitsTheCompanionAndTheCardHasItAll`

### HistoryView

- [ ] W408 · `historyDetailIgnoresASelectionHiddenBySearch`
- [ ] W409 · `historySearchIgnoresLeadingAndTrailingWhitespace`

### TaskBook

- [ ] W410 · `aRestartedBrainStartsANewRecordForTheSameTaskID`
- [ ] W411 · `stepsAndClocksIgnoreStaleRecordsFromHistory`
- [ ] W412 · `olderHistoryFilesStillLoad`
- [ ] W413 · `taskHistoryRetainsOnlyNewestFinishedRunsWithoutDroppingPendingRuns`
- [ ] W414 · `anUnfinishedRecordOfAnEarlierSessionCountsTowardTheHistoryLimit`

### CompanionClient

- [ ] W415 · `privateModeInsertRule`
- [ ] W416 · `privateModeInsertInDriveIsRefusedOffTheSharedApp`
- [ ] W417 · `copyKeepsTheExactAnswer`
- [ ] W418 · `insertGoesToTheBrainThenRunsInTheDryRunExecutor`
- [ ] W419 · `historyReplayIsSentAsAReplayAndNeverRemembered`
- [ ] W420 · `memoryGoesToTheBrainAsOneEvent`
- [ ] W421 · `launchAtLoginIsOffUntilTurnedOn`
- [ ] W422 · `launchAtLoginExplainsApprovalAndErrors`
- [ ] W423 · `microphoneComesFromTheFakeList`

### AppNotes

- [ ] W424 · `offersTheRunningAppsByTheirLocalizedNames`
- [ ] W425 · `runsTheBrainsNotesCommandWithTheChosenName`
- [ ] W426 · `aNameOrNoteThatStartsWithADashIsNeverAnOption`
- [ ] W427 · `notesNameWhoGetsThemLikeTheDisclosure`
- [ ] W428 · `readsTheBrainsAnswer`

### CompanionNotice

- [ ] W429 · `shortLinesFitTheOverlayAndNeverCutAWord`
- [ ] W430 · `everyErrorSaysWhatHappenedInFortyCharacters`
- [ ] W431 · `aLongModelErrorGetsAPlainLineAndTheCardKeepsTheReason`
- [ ] W432 · `aShortErrorIsShownAsItIs`
- [ ] W433 · `theConnectionNoticesFitAndExplain`
- [ ] W434 · `retriesBackOffThenStop`

### Companion

- [ ] W435 · `defaultsKeepTheCurrentBehaviour`
- [ ] W436 · `settingsRoundTrip`
- [ ] W437 · `unreadableOrUnsafeSavedSettingsFallBack`
- [ ] W438 · `systemShortcutsAreRefused`
- [ ] W439 · `escapeAndPlainKeysAreRefused`
- [ ] W440 · `talkAndStopMustDiffer`
- [ ] W441 · `theDefaultIsKeptWithAWarning`
- [ ] W442 · `shortcutsParseAndMapToCarbon`
- [ ] W443 · `memoryKeepsOnlyTasksTheUserStarted`
- [ ] W444 · `microphoneChoiceFallsBackToTheDefault`
- [ ] W445 · `insertTextIsOneSafeLine`
- [ ] W446 · `memoryWriteReadClearAndPermissions`
- [ ] W447 · `memoryIsCappedAndSkipsSecrets`
- [ ] W448 · `memoryRefusesAFolderOthersCanWrite`
- [ ] W449 · `statedPreferences`

## G — Distribution and recovery / Distribuição e recuperação

### UpdateSettings

- [ ] W450 · `dailyUpdateCheckIsOffByDefaultAndTickDoesNothing`
- [ ] W451 · `updateMenuFollowsThePhase`

### UpdateCheck

- [ ] W452 · `versionCompare`
- [ ] W453 · `optInOffMeansNoAutomaticCheck`
- [ ] W454 · `dailyCheckAtMostOnceADay`
- [ ] W455 · `dailyCheckNeverDownloadsOnItsOwn`
- [ ] W456 · `sessionActiveMeansInstallWaits`
- [ ] W457 · `parsesAvailableAndDownloaded`
- [ ] W458 · `parsesOtherStatuses`
- [ ] W459 · `parseFailuresArePlain`
- [ ] W460 · `refusesOfferThatIsNotNewer`
- [ ] W461 · `lastJSONLineWins`
- [ ] W462 · `progressLines`
- [ ] W463 · `argumentsAndInterpreter`
- [ ] W464 · `runnerReadsJSONAndProgressFromAProcess`
- [ ] W465 · `runnerTimesOut`

### UpdateInstall

- [ ] W466 · `trustTable`
- [ ] W467 · `swapThenRollback`
- [ ] W468 · `healthyBrainConfirmsAndNoRollbackIsOffered`
- [ ] W469 · `differentTeamIDRefusedAndAppUnchanged`
- [ ] W470 · `otherRefusalsLeaveAppUnchanged`
- [ ] W471 · `stagedCopyTamperedBeforeInstallIsRefused`
- [ ] W472 · `realCheckerReadsAdhocSignature`
- [ ] W473 · `publisherRequirementIsAuthenticodeVerifiedAndCompiles`
- [ ] W474 · `selfSignedTeamIDIsNotTrusted`
- [ ] W475 · `runningAppWithUnanchoredTeamFallsBackToTheManifestRule`
- [ ] W476 · `tamperedRunningPublisherAppRefusesEvenAnAdhocCandidate`
- [ ] W477 · `symlinkedAppInTheImageIsRefused`
- [ ] W478 · `wholeDiskFromInstallerMetadata`
