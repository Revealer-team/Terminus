#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

typedef NS_ENUM(NSUInteger, RCDemoTarget) {
    RCDemoTargetUnsupported,
    RCDemoTargetLegacy24B156,
    RCDemoTargetDuo24A94425,
    RCDemoTargetX1Phone24A446,
};

FOUNDATION_EXPORT RCDemoTarget RCDemoCurrentTarget(
    NSString * _Nullable * _Nullable machine,
    NSString * _Nullable * _Nullable build);

/// True for targets whose SpringBoard RemoteCall path is not yet validated.
/// The Demo shows the same animated overlay safely inside this app instead.
FOUNDATION_EXPORT BOOL RCDemoLocalOverlayTarget(void);

NS_ASSUME_NONNULL_END
