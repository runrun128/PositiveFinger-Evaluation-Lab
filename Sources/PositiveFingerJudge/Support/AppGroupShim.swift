import Foundation

/// Compatibility shim for the two symbols that `PositiveJudgeAdapter.swift`
/// reads from the app target.
///
/// The real app defines `PositiveActivityStore.appGroupID` as
/// `group.jp.nichinan.PositiveFinger`. The lab deliberately uses a separate
/// defaults suite so the adapter's aggregate comparison counters can never
/// touch the shipping app's App Group.
///
/// This shim is the *only* app-side symbol the vendored engine needs. It has no
/// effect on judgment logic.
enum PositiveActivityStore {
    static let appGroupID = "jp.positivefinger.evaluation-lab"
}
