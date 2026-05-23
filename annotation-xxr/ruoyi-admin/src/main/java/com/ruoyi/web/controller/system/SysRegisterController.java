package com.ruoyi.web.controller.system;

import io.swagger.annotations.Api;
import io.swagger.annotations.ApiImplicitParam;
import io.swagger.annotations.ApiImplicitParams;
import io.swagger.annotations.ApiOperation;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.RegisterBody;
import com.ruoyi.common.utils.StringUtils;
import com.ruoyi.framework.web.service.SysRegisterService;
import com.ruoyi.system.service.ISysConfigService;

/**
 * 注册验证
 * 
 * @author ruoyi
 */
@RestController
@Api("用户注册管理")
public class SysRegisterController extends BaseController
{
    @Autowired
    private SysRegisterService registerService;

    @Autowired
    private ISysConfigService configService;

    @PostMapping("/register")
    @ApiOperation("用户注册功能")
    @ApiImplicitParams({
            @ApiImplicitParam(name = "realName", value = "用户真实姓名", dataType = "String", dataTypeClass = String.class),
            @ApiImplicitParam(name = "userName", value = "用户名", dataType = "String", dataTypeClass = String.class),
            @ApiImplicitParam(name = "password", value = "用户密码", dataType = "String", dataTypeClass = String.class),
            @ApiImplicitParam(name = "title", value = "职称", dataType = "String", dataTypeClass = String.class),
            @ApiImplicitParam(name = "registrationType", value = "注册类型（0:普通用户，1:管理用户）", dataType = "Integer", dataTypeClass = Integer.class),
            @ApiImplicitParam(name = "age", value = "年龄", dataType = "Integer", dataTypeClass = Integer.class),
            @ApiImplicitParam(name = "department", value = "科室", dataType = "String", dataTypeClass = String.class)
    })
    public AjaxResult register(@RequestBody RegisterBody user)
    {
//        if (!("true".equals(configService.selectConfigByKey("sys.account.registerUser"))))
//        {
//            return error("当前系统没有开启注册功能！");
//        }
        String msg = registerService.register(user);
        return StringUtils.isEmpty(msg) ? success() : error(msg);
    }
}
