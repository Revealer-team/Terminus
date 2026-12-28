// Objective-C UI replacement for the SwiftUI Demo. Xcode 26.6 cannot compile
// the iOS 27.2 SwiftUI interface, so the workflow builds this file directly.

#import <UIKit/UIKit.h>
#import <stdlib.h>
#import "bridging_header.h"

@interface DemoViewController : UIViewController
@property(nonatomic, strong) UILabel *statusLabel;
@property(nonatomic, strong) UITextView *console;
@property(nonatomic, strong) UIButton *runButton;
@property(nonatomic, strong) UIButton *clearButton;
@property(nonatomic, assign) DemoPhase phase;
@property(nonatomic, assign) BOOL started;
@end

@implementation DemoViewController

- (NSString *)titleForPhase:(DemoPhase)phase
{
    switch (phase) {
        case DemoPhaseKASLR: return @"defeating kASLR...";
        case DemoPhaseExploit: return @"running exploit...";
        case DemoPhaseFind: return @"finding SpringBoard...";
        case DemoPhaseRemoteCall: return @"remotecalling... (1/3)";
        case DemoPhaseRemoteCall2: return @"remotecalling... (2/3)";
        case DemoPhaseRemoteCall3: return @"remotecalling... (3/3)";
        case DemoPhaseDone: return @"done!";
        case DemoPhaseFailed: return @"failed — reboot and try again";
        case DemoPhaseIdle:
        default: return @"ready";
    }
}

- (NSString *)logFilePath
{
    return [NSHomeDirectory() stringByAppendingPathComponent:
        @"Documents/Demo.log"];
}

- (void)viewDidLoad
{
    [super viewDidLoad];
    self.view.backgroundColor = [UIColor colorWithRed:0.035 green:0.035
                                                   blue:0.045 alpha:1.0];

    self.statusLabel = [[UILabel alloc] initWithFrame:CGRectZero];
    self.statusLabel.textColor = [UIColor colorWithRed:0.35 green:0.85
                                                   blue:1.0 alpha:1.0];
    self.statusLabel.font = [UIFont monospacedSystemFontOfSize:16
                                                         weight:UIFontWeightSemibold];
    self.statusLabel.text = @"ready";
    [self.view addSubview:self.statusLabel];

    self.console = [[UITextView alloc] initWithFrame:CGRectZero];
    self.console.backgroundColor = [UIColor colorWithRed:0.01 green:0.01
                                                     blue:0.015 alpha:1.0];
    self.console.textColor = [UIColor colorWithRed:0.82 green:0.95
                                               blue:0.86 alpha:1.0];
    self.console.font = [UIFont monospacedSystemFontOfSize:11
                                                     weight:UIFontWeightRegular];
    self.console.editable = NO;
    self.console.selectable = YES;
    self.console.layer.cornerRadius = 8.0;
    self.console.layer.borderWidth = 1.0;
    self.console.layer.borderColor = [UIColor colorWithWhite:0.2 alpha:1.0].CGColor;
    self.console.textContainerInset = UIEdgeInsetsMake(10, 8, 10, 8);
    [self.view addSubview:self.console];

    self.runButton = [UIButton buttonWithType:UIButtonTypeSystem];
    [self.runButton setTitle:@"Run tests" forState:UIControlStateNormal];
    self.runButton.titleLabel.font = [UIFont systemFontOfSize:16
                                                   weight:UIFontWeightSemibold];
    [self.runButton addTarget:self action:@selector(run)
             forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:self.runButton];

    self.clearButton = [UIButton buttonWithType:UIButtonTypeSystem];
    [self.clearButton setTitle:@"Clear view" forState:UIControlStateNormal];
    self.clearButton.titleLabel.font = [UIFont systemFontOfSize:15];
    [self.clearButton addTarget:self action:@selector(clearView)
                forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:self.clearButton];

    [[NSNotificationCenter defaultCenter] addObserver:self
        selector:@selector(receiveDemoLog:)
        name:DemoLogLineNotification object:nil];

    NSString *saved = [NSString stringWithContentsOfFile:[self logFilePath]
                                                 encoding:NSUTF8StringEncoding
                                                    error:nil];
    if (saved.length) {
        self.console.text = saved;
        [self scrollToBottom];
    }
    self.phase = DemoPhaseIdle;
}

- (void)dealloc
{
    [[NSNotificationCenter defaultCenter] removeObserver:self];
}

- (void)viewDidLayoutSubviews
{
    [super viewDidLayoutSubviews];
    UIEdgeInsets insets = self.view.safeAreaInsets;
    CGFloat width = self.view.bounds.size.width;
    CGFloat height = self.view.bounds.size.height;
    CGFloat left = insets.left + 16.0;
    CGFloat right = width - insets.right - 16.0;
    CGFloat top = insets.top + 14.0;
    CGFloat bottom = height - insets.bottom - 12.0;
    self.statusLabel.frame = CGRectMake(left, top, right - left, 24.0);
    CGFloat buttonHeight = 42.0;
    CGFloat buttonTop = bottom - buttonHeight;
    self.runButton.frame = CGRectMake(left, buttonTop, 130.0, buttonHeight);
    self.clearButton.frame = CGRectMake(right - 110.0, buttonTop, 110.0,
                                         buttonHeight);
    self.console.frame = CGRectMake(left, top + 34.0, right - left,
                                    buttonTop - top - 46.0);
}

- (void)receiveDemoLog:(NSNotification *)notification
{
    NSString *line = [notification.object isKindOfClass:[NSString class]] ?
        notification.object : @"";
    dispatch_async(dispatch_get_main_queue(), ^{
        NSString *current = self.console.text ?: @"";
        self.console.text = [current stringByAppendingFormat:@"%@\n", line];
        [self scrollToBottom];
    });
}

- (void)scrollToBottom
{
    if (!self.console.text.length) return;
    [self.console scrollRangeToVisible:NSMakeRange(self.console.text.length, 0)];
}

- (void)clearView
{
    // This only clears the screen. Documents/Demo.log remains intact.
    self.console.text = @"";
}

- (void)setPhase:(DemoPhase)phase
{
    _phase = phase;
    if (!self.isViewLoaded) return;
    self.statusLabel.text = [self titleForPhase:phase];
    BOOL canRun = phase == DemoPhaseIdle || phase == DemoPhaseDone ||
                  phase == DemoPhaseFailed;
    self.runButton.enabled = canRun;
    NSString *title = canRun ? @"Run tests" : @"Running...";
    [self.runButton setTitle:title forState:UIControlStateNormal];
    self.statusLabel.textColor = phase == DemoPhaseFailed ?
        [UIColor colorWithRed:1.0 green:0.35 blue:0.35 alpha:1.0] :
        [UIColor colorWithRed:0.35 green:0.85 blue:1.0 alpha:1.0];
}

- (void)viewDidAppear:(BOOL)animated
{
    [super viewDidAppear:animated];
    if (!self.started && [NSProcessInfo.processInfo.arguments
                           containsObject:@"--auto-run"]) {
        self.started = YES;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,
                                      (int64_t)(0.5 * NSEC_PER_SEC)),
                       dispatch_get_main_queue(), ^{
            [self run];
        });
    }
}

- (void)run
{
    if (!(self.phase == DemoPhaseIdle || self.phase == DemoPhaseDone ||
          self.phase == DemoPhaseFailed)) return;
    self.started = YES;
    self.phase = DemoPhaseKASLR;
    UIApplication.sharedApplication.idleTimerDisabled = YES;
    __weak DemoViewController *weakSelf = self;
    RemoteCallRun(^(DemoPhase newPhase) {
        dispatch_async(dispatch_get_main_queue(), ^{
            DemoViewController *strongSelf = weakSelf;
            if (!strongSelf) return;
            strongSelf.phase = newPhase;
            if (newPhase == DemoPhaseFailed) {
                UIApplication.sharedApplication.idleTimerDisabled = NO;
            } else if (newPhase == DemoPhaseDone) {
                // Leave the app so a successful SpringBoard overlay remains
                // visible, matching the original Demo behavior.
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW,
                                              (int64_t)(1.0 * NSEC_PER_SEC)),
                               dispatch_get_main_queue(), ^{
                    SEL suspend = NSSelectorFromString(@"suspend");
                    if ([UIApplication.sharedApplication respondsToSelector:suspend]) {
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Warc-performSelector-leaks"
                        [UIApplication.sharedApplication performSelector:suspend];
#pragma clang diagnostic pop
                    }
                    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,
                                                  (int64_t)(0.5 * NSEC_PER_SEC)),
                                   dispatch_get_main_queue(), ^{
                        exit(0);
                    });
                });
            }
        });
    });
}

@end

@interface DemoSceneDelegate : UIResponder <UIWindowSceneDelegate>
@property(nonatomic, strong) UIWindow *window;
@end

@implementation DemoSceneDelegate
- (void)scene:(UIScene *)scene
    willConnectToSession:(UISceneSession *)session
                 options:(UISceneConnectionOptions *)connectionOptions
{
    (void)session;
    (void)connectionOptions;
    if (![scene isKindOfClass:[UIWindowScene class]]) return;
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController = [DemoViewController new];
    [self.window makeKeyAndVisible];
}
@end

@interface DemoAppDelegate : UIResponder <UIApplicationDelegate>
@end

@implementation DemoAppDelegate
- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary *)launchOptions
{
    (void)application;
    (void)launchOptions;
    return YES;
}
@end

int main(int argc, char *argv[])
{
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil,
            NSStringFromClass([DemoAppDelegate class]));
    }
}
