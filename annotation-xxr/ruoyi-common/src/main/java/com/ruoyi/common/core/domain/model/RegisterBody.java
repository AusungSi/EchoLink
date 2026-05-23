package com.ruoyi.common.core.domain.model;

import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.annotation.Excels;
import com.ruoyi.common.core.domain.entity.SysDept;
import com.ruoyi.common.core.domain.entity.SysRole;
import com.ruoyi.common.xss.Xss;
import lombok.Getter;
import lombok.Setter;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;

import javax.validation.constraints.Email;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.Size;
import java.util.Date;
import java.util.List;

/**
 * 用户注册对象
 * 
 * @author ruoyi
 */
@Getter
@Setter
public class RegisterBody extends LoginBody
{

    private static final long serialVersionUID = 1L;

    /** 用户ID */
    private Long userId;


    /** 用户账号 */
    private String userName;

    /** 用户昵称 */
    private String nickName;

    /** 密码 */
    private String password;

    /** 真实姓名 */
    private String realName;

    /** 年龄 */
    private Integer age;

    /** 职称 */
    private String title;


    /** 科室 */
    private String department;

    /** 注册类型 registration_type （0 普通用户 1管理用户）
     */

    private Integer registrationType;


}
