#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

/// Runs the RemoteCall overlay demo against SpringBoard.
/// stage 0 = finding SpringBoard, 1 = session established (calls starting).
/// Returns 0 on success.
int rc_run(void (^ _Nullable progress)(NSInteger stage));

/// Same as rc_run(), and additionally restyles SpringBoard's text-bearing
/// views (labels, buttons, text fields, text views) with the given font.
/// `fontName` is a UIFont PostScript name (e.g. @"HelveticaNeue"); nil or an
/// empty string behaves exactly like rc_run().
int rc_run_with_font(NSString * _Nullable fontName,
                     void (^ _Nullable progress)(NSInteger stage));

NS_ASSUME_NONNULL_END
